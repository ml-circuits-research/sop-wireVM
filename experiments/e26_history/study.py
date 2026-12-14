"""Matched E18 restarts with real vs permuted earlier exchanges."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import random,sys,torch,json,time
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
from train import base,models,source,samples,shard,save,start,Aligned,archive,targets,a,point_cache
from adapt import blocks
work=base.parent/'e26'
work.mkdir(exist_ok=True)
group='e26'
arms=('permuted','real')

def align(pool,codec,rng,counts):
    """Match on absolute position. Exclude sources that depend on replaced turns."""
    user=codec.control('role:user').astype('e')
    rows=defaultdict(list)
    for x,labels in pool:
        begin=labels[0][0]
        indexes=np.flatnonzero((x[:begin,:16]==user[:16]).all(1))
        if len(indexes)==1:
            counts['single_exchange']+=1
            continue
        assert len(indexes)==2 and indexes[0]==0 and np.array_equal(x[indexes[1]],user)
        cut=int(indexes[1])
        if any(0<=src<cut for _,_,sources in labels for src in sources):
            counts['prior_copy']+=1
            continue
        rows[cut].append((x,labels))
    for cut,items in sorted(rows.items()):
        if len(items)<2:
            counts['unpaired']+=len(items)
            continue
        rng.shuffle(items)
        for j,(x,labels) in enumerate(items):
            other=items[j-1][0]
            if np.array_equal(other[:cut],x[:cut]):
                counts['identical']+=1
                continue
            counts.update(pairs=1,history_positions=cut,all_positions=len(x))
            yield x,labels,other[:cut]

def stream(codec,counts,digest):
    rng=random.Random(73)
    sources=list(map(shard,range(145)))
    rng.shuffle(sources)
    manifest=json.loads((root.parent/'e20_generalize/sources.json').read_text())
    for j in range(0,len(sources),10):
        names=sources[j:j+10]
        for name in names:
            assert json.loads((base.parent/'e20'/(name+'.json')).read_text())==manifest[name]
        rows=list(align(samples(names,codec),codec,rng,counts))
        rng.shuffle(rows)
        rows.sort(key=lambda item:len(item[0]))
        starts=list(range(0,len(rows),40))
        rng.shuffle(starts)
        for i in starts:
            part=rows[i:i+40]
            batch=a.pack_batch([(x,labels) for x,labels,_ in part],device='cpu')
            permuted=batch[0].clone()
            for k,(_,_,prior) in enumerate(part):
                permuted[k,:len(prior)]=torch.from_numpy(prior)
            for tensor in batch[1:]:digest.update(tensor.numpy().tobytes())
            shared=(*batch[1:],*targets(batch,codec))
            yield {'permuted':(permuted,*shared),'real':(batch[0],*shared)}

def training():
    torch.set_num_threads(1)
    cfg,state=archive.unpack(source/'assistant.zip')
    assert cfg['pure']
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    control=torch.as_tensor(np.stack([codec.control(k)[:16] for k in
        ('role:user','role:assistant','end:turn','end:sentence')]),dtype=torch.float16)
    trial={}
    for tag in arms:
        net=Aligned(cfg['width'],cfg['layers'],dropout=0.,pure=True).to(a.DEVICE)
        net.load_state_dict(state)
        for name,p in net.named_parameters():
            p.requires_grad_(name.startswith('blocks.') and ('.attn.' in name or '.proj.' in name))
        params=[p for p in net.parameters() if p.requires_grad]
        assert len(params)==24
        opt=torch.optim.AdamW(params,lr=.000025,betas=(.9,.98),weight_decay=.01,fused=a.DEVICE=='cuda')
        trial[tag]=(net,opt,params,Counter(trainable=sum(p.numel() for p in params)))
    rehearsal=json.loads((root.parent/'e18_topics/brief.json').read_text())
    practice=blocks(rehearsal,False,random.Random(37),base.parent/'e18/batches')
    counts=Counter()
    digest=sha256()
    stats=Counter()
    def snapshot(label):
        for tag,(net,_,_,loss) in trial.items():
            metadata=dict(**stats,**loss,**counts,label_hash=digest.hexdigest())
            save(net,tag+label,cfg,step,metadata,experiment=group,dest=root)
    for step,paired in enumerate(stream(codec,counts,digest),1):
        batch=paired['real']
        keep=next(practice)
        stats.update(steps=1,items=len(batch[0])+len(keep[0]),natural=len(batch[0]),practice=len(keep[0]))
        for name,entry in [('natural',batch),('practice',keep)]:
            acts=entry[3][:,0]
            stats[name+'_reply_wires']+=int(((acts!=codec.ids[a.TURN])&(acts!=codec.ids[a.SENT])).sum())
            stats[name+'_turns']+=int((acts==codec.ids[a.TURN]).sum())
            x=entry[0]
            markers=sum(int((x[:,:,:16]==k).all(-1).sum()) for k in control)
            stats[name+'_wires']+=int((x[:,:,:16]!=0).any(-1).sum())-markers
        fit=tuple(t.to(a.DEVICE) for t in keep)
        for tag,(net,opt,params,losses) in trial.items():
            opt.zero_grad(set_to_none=True)
            observed=tuple(t.to(a.DEVICE) for t in paired[tag])
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                natural=net.objective(observed,codec.book)
                practice_loss=net.objective(fit,codec.book)
                loss=practice_loss+.20*natural
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
            opt.step()
            losses.update(soda_loss=natural.item(),practice_loss=practice_loss.item())
        if step%100==0:
            print(step,stats['natural'],round(time.monotonic()-start,1),*[round(t[3]['soda_loss']/step,5) for t in trial.values()],flush=True)
        if step==800:snapshot('-800')
    assert counts['pairs']==stats['natural'] and step<=3670
    snapshot('')
    print(stats,counts,flush=True)
if __name__=='__main__':training()
