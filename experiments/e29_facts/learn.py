"""Single, matched follow-on curriculum. The only supervised answer is the last turn."""
import json,sys,time,random,hashlib,shutil,copy
import numpy as np
import torch
from torch.nn import functional as F
import memory
from features import cache,work,base,root,point_cache,reading,a
from wirevm import archive,distribution
from wirevm.point import PointVSA
from wirevm.circuit import CircuitVSS
models=base/'models'
dest=models/'e29'
source=base/'e28/paired'
kinds=('wire','point','circuit')
names=tuple(f'{k}{depth}' for k in kinds for depth in (6,12))
passes=8

def data(manifest,vocab,schema):
    rows=[]
    for name,info in manifest.items():
        assert all(info[k]==v for k,v in point_cache.key(name,schema,vocab).items())
        for key,ext in [('wire','.vsa'),('turn','.npz')]:
            assert info[key]==point_cache.checksum(cache/(name+ext))
        with np.load(cache/(name+'.npz')) as f:
            points,index,offsets=f['values'],f['index'],f['offsets']
        k=0
        with (cache/(name+'.vsa')).open('rb') as f:
            for chunk in memory.windows(f,cache):
                for x,labels in chunk:
                    turns=index[offsets[k]:offsets[k+1]]
                    assert len(turns)%2==0 and len(turns)>=2
                    rows.append((x,labels,points,turns))
                    k+=1
        assert k==info['items']==len(offsets)-1
    return rows

def batches(rows,epoch):
    order=list(range(len(rows)))
    rng=random.Random(371+epoch)
    rng.shuffle(order)
    order.sort(key=lambda i:len(rows[i][0]))
    starts=list(range(0,len(order),32))
    rng.shuffle(starts)
    for start in starts:
        ids=order[start:start+32]
        group=[rows[i] for i in ids]
        x=a.pack_batch([(x,y) for x,y,_,_ in group],device='cpu')
        lengths=[len(z) for _,_,_,z in group]
        t=np.zeros((len(ids),max(lengths),8192),dtype=np.int8)
        for i,(_,_,p,z) in enumerate(group):t[i,:len(z)]=p[z]
        yield ids,x,torch.from_numpy(t),torch.tensor(lengths)-1

def deepen(net):
    # Start the extra six residual blocks as identity functions, as in E24.
    blocks=[]
    for block in list(net.blocks)[:-1]:
        extra=copy.deepcopy(block)
        for layer in (extra.proj,extra.mlp[2]):
            torch.nn.init.zeros_(layer.weight)
            torch.nn.init.zeros_(layer.bias)
        blocks.extend((block,extra))
    net.blocks=torch.nn.Sequential(*blocks,net.blocks[-1])

def load():
    nets={}
    configs={}
    for k in kinds:
        path=models/'e19/direct/focused.zip' if k=='circuit' else source/(k+'-focused')/'assistant.zip'
        cfg,state=archive.unpack(path)
        net=(CircuitVSS(**cfg['config']) if k=='circuit' else
             PointVSA(dropout=.05) if k=='point' else a.Assistant(dropout=.05,pure=True))
        net.load_state_dict(state)
        net.drop.p=.05
        for depth in (6,12):
            name=f'{k}{depth}'
            arm=copy.deepcopy(net)
            config=copy.deepcopy(cfg)
            if depth==12:deepen(arm)
            if k=='circuit':config['config'].update(layers=depth,dropout=.05)
            else:config['layers']=depth
            print(name,sum(p.numel() for p in arm.parameters()),flush=True)
            nets[name]=arm.cuda()
            configs[name]=config
    return nets,configs

def save(nets,configs,vocab,epoch,steps):
    for k,net in nets.items():
        folder=dest/k/str(epoch)
        folder.mkdir(exist_ok=True,parents=True)
        cfg=configs[k].copy()
        if k.startswith('circuit'):
            cfg.update(stage='facts-'+str(epoch),step=cfg['step']+steps,vocab=vocab)
            archive.pack(folder/'circuit.zip',net,int8=True,**cfg)
        else:
            cfg.update(vocab=vocab,steps=cfg['steps']+steps,epoch=epoch)
            archive.pack(folder/'assistant.zip',net,int8=True,**cfg)
            shutil.copy(models/'e18/wave-22/brief/decodeNL.zip',folder/'decodeNL.zip')
            distribution.build(folder,folder/'chat.zip')

def run():
    assert a.DEVICE=='cuda'
    torch.set_num_threads(1)
    torch.manual_seed(371)
    dest.mkdir(exist_ok=True,parents=True)
    nets,cfg=load()
    opts={k:torch.optim.AdamW(n.parameters(),lr=.00012,weight_decay=.04,betas=(.9,.98),fused=True) for k,n in nets.items()}
    manifest=json.loads((root/'sources.json').read_text())
    vocab=json.loads((work/'vocab.json').read_text())
    schema=reading.declared_schema()
    for k in ['wire6','point6','wire12','point12']:
        assert cfg[k]['schema']==schema and all(vocab[w]==n for w,n in cfg[k]['vocab'].items())
    codec=a.Codec(schema,vocab,None)
    end=torch.as_tensor(codec.control('end:turn'),device='cuda')
    rows=data(manifest,vocab,schema)
    state=dest/'resume.pt'
    report=[]
    if state.exists():
        ck=torch.load(state,map_location='cpu',weights_only=True)
        assert ck['manifest']==manifest
        for k in names:
            nets[k].load_state_dict(ck['nets'][k])
            opts[k].load_state_dict(ck['opts'][k])
        torch.cuda.set_rng_state(ck['rng'])
        report=ck['report']
    print('loaded',len(rows),len(vocab),len(report),flush=True)
    for epoch in range(len(report)+1,passes+1):
        start=time.monotonic()
        h=hashlib.sha256()
        count=targets=0
        costs={k:0. for k in names}
        for step,(ids,batch,points,last) in enumerate(batches(rows,epoch),1):
            h.update(np.asarray(ids,dtype='<i8').tobytes())
            count+=len(ids)
            actions=batch[3][:,0]
            stop=actions==codec.ids[a.TURN]
            targets+=int(((actions!=codec.ids[a.SENT])&~stop).sum())
            assert int(stop.sum())==len(ids) and ((batch[2]+1<batch[0].shape[1])|stop).all()
            batch=tuple(v.cuda() for v in batch)
            point=points.cuda().float()/24
            roles=torch.arange(point.shape[1],device='cuda')[None,:].expand(len(ids),-1)%2
            for k,net in nets.items():
                torch.cuda.manual_seed(371+epoch*100000+step)
                opt=opts[k]
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16):
                    if k.startswith('wire'):loss=memory.objective(net,batch,codec.book)
                    elif k.startswith('point'):loss=net.objective(*batch[:3],stop.cuda(),end)
                    else:
                        p,q=net.supervised(point,roles,(torch.arange(len(ids),device='cuda'),last.cuda()))
                        loss=1-F.cosine_similarity(p.float(),q.float(),dim=-1).mean()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                costs[k]+=loss.item()
            if step==1 or step%500==0:print(epoch,step,targets,round(time.monotonic()-start,1),flush=True)
        assert count==len(rows) and targets==sum(t['targets'] for t in manifest.values())
        report.append(dict(epoch=epoch,steps=step,targets=targets,items=count,order=h.hexdigest(),
                           seconds=round(time.monotonic()-start,2),mean_loss={k:v/step for k,v in costs.items()}))
        if epoch in (1,4,passes):save(nets,cfg,vocab,epoch,step*epoch)
        torch.save(dict(report=report,manifest=manifest,nets={k:n.state_dict() for k,n in nets.items()},
                       opts={k:o.state_dict() for k,o in opts.items()},rng=torch.cuda.get_rng_state()),state.with_suffix('.tmp'))
        state.with_suffix('.tmp').replace(state)
        (work/'progress.tmp').write_text(json.dumps(report,indent=2)+'\n')
        (work/'progress.tmp').replace(work/'progress.json')
        print(report[-1],flush=True)
if __name__=='__main__':run()
