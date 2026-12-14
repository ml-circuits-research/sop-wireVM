"""Same 100 problems, training order, VSA dimension and initial function at two depths."""
import torch,random,sys,json,copy,hashlib
from collections import Counter
from suite import dataset,root,base,work,terms
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import encode,a
from train import batches,source,save,Aligned,archive,point_cache
from adapt import blocks
parent=base/'models/e23/continue64-8/assistant.zip'
def grow(net):
    layers=list(net.blocks)
    new=[]
    for layer in layers[:-1]:
        extra=copy.deepcopy(layer)
        for head in (extra.proj,extra.mlp[2]):
            torch.nn.init.zeros_(head.weight)
            torch.nn.init.zeros_(head.bias)
        new.extend([layer,extra])
    net.blocks=torch.nn.Sequential(*new,layers[-1])
def load():
    cfg,state=archive.unpack(parent)
    stock,_=archive.unpack(source/'assistant.zip')
    pool=list(dataset())
    missing={v for _,s,_,(u,r) in pool if s=='train' for v in terms(r) if v not in cfg['vocab'] and v not in terms(u)}
    cfg['vocab']={**stock['vocab'],**cfg['vocab'],**dict.fromkeys(sorted(missing),1)}
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    shared={v for i,s,n,(u,r) in pool if s=='train' and i<=60 for v in set(terms(u))&set(terms(r)) if len(v)>1 and v.lower() not in ('is','in','my','me','your','you','the','that','and','say','do','color','what','of','how','to','about','like','it')}
    old=codec.prefer_copy
    codec.prefer_copy=lambda w: w in shared or old(w)
    print('extra',len(missing),'copy',len(shared),flush=True)
    return cfg,state,codec,pool

def run(tags):
    torch.set_num_threads(1)
    cfg,state,codec,pool=load()
    data=[(i,n,s,encode(codec,ts)) for i,s,n,ts in pool if s!='test']
    bad=[(i,n,s) for i,n,s,x in data if x is None]
    assert not bad,bad[:10]
    cal=[p for i,n,s,p in data if s=='cal']
    for tag in tags:
        depth,size=map(int,tag.split('x'))
        net=Aligned(cfg['width'],6,dropout=.03,pure=True).to(a.DEVICE)
        net.load_state_dict(state)
        net.eval()
        with torch.no_grad():
            x=a.pack_batch(cal[:32])[0].float()
            y=net.encode(x)
            if depth==12:grow(net)
            assert torch.equal(y,net.encode(x))
            del x,y,net.states
        rows=[p for i,n,s,p in data if s=='train' and n<size]
        assert len(rows)==size*100 and depth in (6,12) and size in (8,32,64)
        opt=torch.optim.AdamW(net.parameters(),lr=.00012,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
        torch.manual_seed(37)
        practice=blocks(json.loads((root.parent/'e18_topics/brief.json').read_text()),False,random.Random(37),base/'e18/batches')
        stats=Counter(parameters=sum(p.numel() for p in net.parameters()),tasks=100,distinct=len(rows))
        log=[]
        total=16*64//size
        for epoch in range(1,total+1):
            net.train()
            for batch in batches(rows,random.Random(37+epoch),codec,Counter()):
                seq=[('skill',batch)]
                if (stats['skill_steps']+1)%4==0:seq.append(('practice',next(practice)))
                for name,part in seq:
                    stats.update(steps=1,items=len(part[0]),wires_out=int(((part[3][:,0]!=codec.ids[a.SENT])&(part[3][:,0]!=codec.ids[a.TURN])).sum()))
                    stats[name+'_steps']+=1
                    x=tuple(t.to(a.DEVICE) for t in part)
                    opt.zero_grad(set_to_none=True)
                    with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                        loss=net.objective(x,codec.book)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                    opt.step()
                    stats[name+'_loss']+=loss.item()
            if epoch%(64//size):continue
            net.eval()
            with torch.inference_mode():
                def diagnostic(rows):
                    result=[]
                    for part in batches(rows.copy(),random.Random(9),codec,Counter()):
                        loss=net.objective(tuple(t.to(a.DEVICE) for t in part),codec.book)
                        result.append(loss.item())
                    return round(sum(result)/len(result),5)
                log.append(dict(epoch=epoch,steps=stats['steps'],training=diagnostic([p for i,n,s,p in data if s=='train' and n<4]),calibration=diagnostic(cal)))
                print(tag,log[-1],flush=True)
            if epoch in (total//4,total//2,total):
                name=tag+'-'+str(stats['skill_steps'])
                save(net,name,dict(cfg,layers=depth),stats['steps'],stats,experiment='e24',dest=root)
                f=root/name/'train.json'
                output=json.loads(f.read_text())
                output.update(initial=point_cache.checksum(parent),losses=log)
                f.write_text(json.dumps(output,indent=2)+'\n')
        assert stats['steps']==4000
if __name__=='__main__':run(sys.argv[1:] or ['6x64','12x64'])
