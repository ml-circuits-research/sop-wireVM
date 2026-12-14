"""Learn a VSA role transformation from aligned source and destination points on memory only."""
import torch,random,time
from torch.nn import functional as F
from learn import base,root,archive,a,point_cache,blocks,save,json
from collections import Counter
from wirevm.point import ReboundPoint
from modules import sources,select

def run():
    torch.set_num_threads(1)
    torch.manual_seed(371)
    path=base/'models/e25/pointattention-3670/assistant.zip'
    cfg,state=archive.unpack(path)
    net=ReboundPoint()
    missing,extra=net.load_state_dict(state,strict=False)
    assert len(missing)==4 and not extra
    for k,p in net.named_parameters():p.requires_grad_(k in missing)
    net.to(a.DEVICE).eval()
    params=list(net.transform.parameters())
    opt=torch.optim.AdamW(params,lr=.001,betas=(.9,.98),weight_decay=.04)
    items,_=select(sources(),'memory')
    stats=Counter()
    stats['initial']=point_cache.checksum(path)
    stats['trainable']=sum(p.numel() for p in params)
    start=time.monotonic()
    pool=[]
    for batch in blocks(dict(sources=items),False,random.Random(37),base/'e18/batches'):
        x,rows,cols,actions,src=batch[:5]
        latest=src.amax(-1)
        keep=(latest>=0)&((src<0)|(src==latest[:,None])).all(-1)
        if not keep.any():continue
        i,j,k=rows[keep],cols[keep],latest[keep]
        assert (k<=j).all() and (j+1<x.shape[1]).all()
        with torch.no_grad():
            x=x.float().to(a.DEVICE)
            h=net.encode(x)
            pool.append((h[i,j],h[i,k],x[i,k,:a.DIM],x[i,j+1,:a.DIM]))
    inputs=[torch.cat(t) for t in zip(*pool)]
    stats['distinct_targets']=len(inputs[0])
    print(stats,flush=True)
    trace=[]
    for epoch in range(1,9):
        for ids in torch.randperm(len(inputs[0]),device=a.DEVICE).split(128):
            h,s,p,y=[v[ids] for v in inputs]
            opt.zero_grad(set_to_none=True)
            loss=1-F.cosine_similarity(net.change(h,s,p),y,dim=-1).mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
            opt.step()
            stats.update(steps=1,target_wires=len(ids))
            stats['loss']+=loss.item()
        trace.append(dict(steps=stats['steps'],seconds=round(time.monotonic()-start,1),loss=stats['loss']/stats['steps']))
        print(trace[-1],flush=True)
    save(net,'pointrebind',dict(cfg,rebind=True),epoch,dict(stats),trace)
if __name__=='__main__':run()
