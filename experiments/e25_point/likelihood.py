"""Assess teacher-forced SODA turns. Four-way calibrated perplexity is common to both heads."""
import sys,math,time,json,random
from collections import Counter
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from panel import root,base,work,positions,soda
from wirevm import assistant as a,distribution
from wirevm.point import PointVSA, AttentionPoint, load_predictor
from generate import resolve

def load(tag):
    with distribution.directory(resolve(tag)) as folder:
        codec,net,_=load_predictor(folder)
    return codec,net

def cases(codec):
    # Chosen histories stay within their own calibration or test partition.
    rows=soda()
    for k,(_,uid,ts) in enumerate(rows):
        start,n=(0,1024) if k<1024 else (1024,3072)
        pool=[rows[start+(k-start+j)%n][2] for j in (0,71,189,517)]
        target=ts[3]
        contexts=[x[:3] for x in pool]+[ts[2:3],ts[:2]+[pool[1][2]]]
        group=[]
        for ctx in contexts:
            offset=sum(map(positions,ctx))+1
            (sample,)=codec.chunks(ctx+[target],score_from=offset)
            if any(codec.ids[a.UNKNOWN] in ids for pos,ids,src in sample[1]):break
            group.append(sample)
        if len(group)==len(contexts):yield k,group

def losses(net,codec,x,rows,cols,actions,src):
    h=net.encode(x.float())
    if isinstance(net,PointVSA):
        gold=x[rows,(cols+1).clamp_max(x.shape[1]-1),:a.DIM].float()
        end=torch.as_tensor(codec.control('end:turn')[:a.DIM],device=x.device)
        gold=torch.where((actions[:,0]==codec.ids[a.TURN])[:,None],end,gold)
        pred=net.points(x,h)[rows,cols] if isinstance(net,AttentionPoint) else net.project(h[rows,cols])
        cost=1-F.cosine_similarity(pred,gold,dim=-1)
        return rows,cost
    start=net.state(h[rows,cols]).unsqueeze(0)
    y,_=net.fields(codec.book[F.pad(actions[:,:-1].clamp_min(0),(1,0))],start)
    valid=actions>=0
    scores=net.scores(y[valid],codec.book)
    costs=F.cross_entropy(scores,actions[valid],reduction='none')
    which,field=(src>=0).nonzero(as_tuple=True)
    if len(which):
        keys=net.source(h)[rows[which]]
        attn=(keys*net.copy(y[which,field])[:,None]).sum(-1)/math.sqrt(96)
        future=torch.arange(x.shape[1],device=x.device)[None]>cols[which,None]
        extra=F.cross_entropy(attn.masked_fill(future,-1e4),src[which,field],reduction='none')
        costs[src[valid]>=0]+=extra
    return rows[:,None].expand_as(actions)[valid],costs

def score(net,codec,part):
    batch=a.pack_batch(part)
    ids,cost=losses(net,codec,*batch)
    total=torch.zeros(len(part),device=a.DEVICE).scatter_add_(0,ids,cost.float())
    n=torch.zeros_like(total).scatter_add_(0,ids,torch.ones_like(cost))
    return torch.stack([total,n],1).cpu().numpy()
def report(tag,data):
    ix=np.array([r[0] for r in data])
    values=np.array([r[1] for r in data])
    mean=values[:,:,0]/values[:,:,1]
    dev=mean[ix<1024]
    test=mean[ix>=1024]
    def nll(rows,beta):
        z=-beta*rows[:,:4]
        return np.logaddexp.reduce(z,axis=1)-z[:,0]
    grid=[0,*np.geomspace(.01,1000,251)]
    beta=min(grid,key=lambda t:nll(dev,t).mean())
    def rates(delta):
        return dict(gain=float(delta.mean()),win=float(((delta>1e-7)+.5*(abs(delta)<=1e-7)).mean()))
    total,n=values[ix>=1024,0,:].sum(0)
    point=tag.startswith('point')
    return dict(cal=len(dev),test=len(test),temperature_inverse=float(beta),four_way_ppl=float(np.exp(nll(test,beta).mean())),
                four_way_top1=float(((test[:,0:1]==test[:,:4].min(1,keepdims=True)).ravel()/((test[:,:4]==test[:,:4].min(1,keepdims=True)).sum(1))).mean()),
                prior=rates(test[:,4]-test[:,0]),current=rates(test[:,5]-test[:,0]),vs_wrong=rates(test[:,1]-test[:,0]),
                **({'mean_point_cosine':1-float(total/n)} if point else {'action_nll':float(total/n),'action_perplexity':float(np.exp(total/n))}))
@torch.inference_mode()
def run(tags):
    torch.set_num_threads(1)
    items=None
    for tag in tags:
        for _ in range(1200):
            if tag=='e18' or (root/(tag+'.json')).exists():break
            time.sleep(2)
        codec,net=load(tag)
        if items is None:
            items=list(cases(codec))
            ids=codec.ids
        assert ids==codec.ids
        points=[]
        for j in range(0,len(items),6):
            group=items[j:j+6]
            scores=score(net,codec,[x for k,examples in group for x in examples]).reshape(len(group),6,2)
            points.extend((k,s) for (k,_),s in zip(group,scores,strict=True))
        result=report(tag,points)
        np.savez_compressed(work/(tag+'-costs.npz'),indices=[k for k,_ in points],losses=[s for k,s in points])
        (root/(tag+'-likelihood.json')).write_text(json.dumps(result,indent=2)+'\n')
        print(tag,result,flush=True)
if __name__=='__main__':run(sys.argv[1:])
