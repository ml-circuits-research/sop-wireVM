"""Common random initialization, identical cached inputs. Only the prediction head changes."""
from pathlib import Path
from collections import Counter
import sys,torch,json,random,math,time,hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e24_hundred'))
from capacity import load,encode,base,archive,batches,blocks,Aligned,a,point_cache,grow
from wirevm.point import PointVSA
from wirevm import distribution
import shutil,subprocess
work=base/'e25'
work.mkdir(exist_ok=True)
def stream(rows,codec,manifest):
    # Spread the full practice pass across sixteen sweeps of every skill.
    prior=blocks(manifest,False,random.Random(37),base/'e18/batches')
    total=sum(s['batches'] for s in manifest['sources'].values())
    used=0
    for epoch in range(1,17):
        for i,batch in enumerate(batches(rows,random.Random(37+epoch),codec,Counter()),1):
            yield 'skills',batch
            goal=total*((epoch-1)*200+i)//3200
            while used<goal:
                yield 'practice',next(prior)
                used+=1
        yield 'end',epoch
    assert used==total and next(prior,None) is None
def natural(manifest):
    digest=hashlib.sha256()
    total=sum(s['batches'] for s in manifest['sources'].values())
    for i,batch in enumerate(blocks(manifest,True,random.Random(37),base/'e25/batches'),1):
        digest.update(batch[3].numpy().tobytes())
        digest.update(batch[4].numpy().tobytes())
        yield 'mixed',batch
        if i%500==0 and i<total:yield 'end',i
    print('action and source checksum',digest.hexdigest(),flush=True)
    yield 'end',i

def save(net,kind,cfg,epoch,stats,trace):
    tag=kind+'-'+str(epoch)
    folder=base/'models/e25'/tag
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/'assistant.zip'
    config=dict(cfg,epoch=epoch,steps=stats['steps'],architecture='pointVSA-v1' if kind.startswith('point') else 'assistant-v1')
    archive.pack(path,net,int8=True,**config)
    shutil.copy(base/'models/e23/continue64-8/decodeNL.zip',folder/'decodeNL.zip')
    distribution.build(folder,folder/'chat.zip')
    if kind.startswith('wire'):
        subprocess.run([sys.executable,'browser/export.py',folder/'chat.zip',folder/'browser.zip'],check=True,stdout=subprocess.DEVNULL)
    file=folder/'chat.zip'
    report=dict(model=kind,seed=371,parameters=sum(p.numel() for p in net.parameters()),
                stats=stats,trajectory=trace,bytes=file.stat().st_size,digest=point_cache.checksum(file))
    (root/(tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')
def train(kinds,large=False,modules=None):
    torch.set_num_threads(1)
    if large:
        cfg,_=archive.unpack(base/'models/e18/wave-22/brief/assistant.zip')
        codec=a.Codec(cfg['schema'],cfg['vocab'],None)
        pool=[]
    else:cfg,_,codec,pool=load()
    samples=[encode(codec,ts) for i,s,n,ts in pool if s=='train']
    assert large or (len(samples)==6400 and all(samples))
    manifest=json.loads((root.parent/'e18_topics/brief.json').read_text())
    end=torch.as_tensor(codec.control('end:turn'),device=a.DEVICE)
    total=3200+sum(x['batches'] for x in manifest['sources'].values())
    suffix=''
    if large:
        from modules import select,sources
        manifest['sources'],suffix=select(sources(),modules)
        mapping=base/'e25/batches'
        mapping.mkdir(exist_ok=True)
        for name,spec in manifest['sources'].items():
            path=(base/('e16' if name.startswith('scale-') else 'e18')/'batches'/name).resolve()
            assert path.is_dir()
            if not (mapping/name).exists():(mapping/name).symlink_to(path,target_is_directory=True)
            assert (mapping/name).resolve()==path
        total=sum(s['batches'] for s in manifest['sources'].values())
        print('mixed',total,{k:sum(s[k] for s in manifest['sources'].values()) for k in ('items','wires','target_wires')},flush=True)
    for kind in kinds:
        assert kind in ('point','wire','point12','wire12','pointbind')
        torch.manual_seed(371)
        net=(PointVSA() if kind.startswith('point') else Aligned(384,6,dropout=.03,pure=True)).to(a.DEVICE)
        depth=12 if kind.endswith('12') else 6
        if depth==12:grow(net)
        if kind=='pointbind':
            from binding import Unbinding
            unbind=Unbinding(codec,a.DEVICE)
        opt=torch.optim.AdamW(net.parameters(),lr=.0005,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
        torch.manual_seed(373)
        stats=Counter()
        if suffix:stats['sources']=list(manifest['sources'])
        trace=[]
        start=time.monotonic()
        for name,batch in (natural(manifest) if large else stream(samples.copy(),codec,manifest)):
            if name=='end':
                row=dict(epoch=batch,steps=stats['steps'],seconds=round(time.monotonic()-start,1),
                         loss=round(stats['loss']/stats['steps'],6),wires=stats['target_wires'])
                trace.append(row)
                print(kind,row,flush=True)
                if batch in ((2000,total) if large else (4,16)):save(net,kind+('-mix'+suffix if large else ''),dict(cfg,layers=depth),batch,dict(stats),trace)
                continue
            x,rows,cols,actions=batch[:4]
            ends=actions[:,0]==codec.ids[a.TURN]
            wires=int((~ends & (actions[:,0]!=codec.ids[a.SENT])).sum())
            assert not ((cols+1>=x.shape[1])&~ends).any()
            stats.update(items=len(x),steps=1,target_wires=wires)
            stats[name]+=len(x)
            step=stats['steps']
            opt.param_groups[0]['lr']=.0005*min(1,step/200)*(.1+.9*(1+math.cos(math.pi*step/total))/2)
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                if kind.startswith('point'):
                    aux=None
                    if kind=='pointbind':
                        act=actions.to(a.DEVICE)
                        aux=lambda p:.05*unbind.loss(p,act)
                    loss=net.objective(*(t.to(a.DEVICE) for t in (x,rows,cols,ends)),end,aux)
                else:loss=net.objective(tuple(t.to(a.DEVICE) for t in batch),codec.book)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            stats['loss']+=loss.item()
        assert stats['steps']==total
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--mixed',action='store_true')
    parser.add_argument('--modules',help='comma-separated families or exact sources in modules.csv')
    parser.add_argument('kinds',nargs='*')
    args=parser.parse_args()
    train(args.kinds or ['point','wire'],args.mixed or args.modules is not None,args.modules)
