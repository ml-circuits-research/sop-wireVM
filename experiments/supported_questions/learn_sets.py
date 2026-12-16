"""Maximize probability of the supported set on the original training schedule."""
import json

import numpy as np
import torch
from torch.nn.functional import cross_entropy

from targets import c,q,data,PLAN,STORE,TRAIN,HERE,index
from repeat_fit import SEEDS,all_models,REPEAT
from fit_actions import PASSES,BATCH
from wirevm.tools.acquisition import Acquisition

FIT=HERE/'fit.json'


def loss(scores,y,positive):
    # CE(y) minus log sum_a exp(s_a-s_y). Singleton correction is zero.
    offset=scores.gather(1,y[:,None])
    mass=torch.logsumexp((scores-offset).masked_fill(~positive,-torch.inf),1)
    return (cross_entropy(scores,y,reduction='none')-mass).mean()


def inputs(device):
    x,groups,_=c.load('train')
    additions={t['row']:t for t in data()}
    records=[]
    for uid,rows in index(groups):
        for j,(pos,start,n,target) in enumerate(rows):
            added=additions.pop(pos,None)
            if added:
                assert (uid,j,n,target)==tuple(added[k] for k in ('dialogue','position','size','historical'))
                bits=added['choices']
                ids=[i for i in range(n) if bits>>i&1]
            else:
                ids=[target]
            records.append((start,n,target,ids))
    assert not additions and len(records)==34103
    meta=torch.tensor([r[:3] for r in records])
    positive=torch.zeros((len(records),int(meta[:,1].max())),dtype=torch.bool)
    for j,(_,_,_,ids) in enumerate(records):
        positive[j,ids]=True
    assert positive[torch.arange(len(records)),meta[:,2]].all()
    return torch.from_numpy(x).to(device),meta,positive.to(device)


def train(bundle,seed,control,variant):
    x,meta,positive=bundle
    starts,lengths,targets=meta.T
    torch.manual_seed(seed)
    net=Acquisition(x.shape[1]).to(x.device)
    net.center.copy_(control.center)
    net.scale.copy_(control.scale)
    opt=torch.optim.AdamW(net.parameters(),lr=.002)
    y=targets.to(x.device)
    losses=[]
    schedule=[]
    for _ in range(PASSES):
        batches=[]
        for piece in torch.randperm(len(lengths)).split(BATCH*12):
            batches.extend(piece[lengths[piece].argsort(stable=True)].split(BATCH))
        acc=torch.zeros((),device=x.device)
        for j in torch.randperm(len(batches)):
            b=batches[j]
            schedule.append(b.numpy().tobytes())
            cols=torch.arange(int(lengths[b].max()))
            valid=cols<lengths[b,None]
            ids=(starts[b,None]+cols).masked_fill(~valid,0)
            score,_=net(x[ids.to(x.device)],valid.to(x.device))
            take=b.to(x.device)
            cost=loss(score,y[take],positive[take,:len(cols)]) if variant else cross_entropy(score,y[take])
            opt.zero_grad(set_to_none=True)
            cost.backward()
            opt.step()
            acc+=len(b)*cost.detach()
        losses.append(round(float(acc)/len(lengths),6))
    net.cpu().eval()
    if variant:
        path=STORE/(str(seed)+'.npz')
        net.save(path)
        reference=Acquisition.load(path)
    else:
        reference=control
    assert all(torch.equal(t,reference.state_dict()[k]) for k,t in net.state_dict().items())
    report=dict(losses=losses,updates=len(schedule),schedule=q.sha(b''.join(schedule)))
    if variant:
        report.update(bytes=path.stat().st_size,sha256=q.sha(path.read_bytes()))
    return report


def actors():
    meta=q.load(FIT)
    assert meta['design']==PLAN and meta['targets']==q.sha(TRAIN.read_bytes())
    assert meta['parent']==q.sha(REPEAT.read_bytes())
    result=[]
    for seed,old in zip(SEEDS,all_models()[::2],strict=True):
        path=STORE/(str(seed)+'.npz')
        assert q.sha(path.read_bytes())==meta['variants'][str(seed)]['sha256']
        result.extend((old,Acquisition.load(path)))
    return result


if __name__=='__main__':
    torch.set_num_threads(2)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    report=dict(design=PLAN,targets=q.sha(TRAIN.read_bytes()),parent=q.sha(REPEAT.read_bytes()),
                passes=PASSES,batch=BATCH,device=torch.cuda.get_device_name(0) if device=='cuda' else device,
                variants={})
    bundle=inputs(device)
    for seed,ctrl in zip(SEEDS,all_models()[::2],strict=True):
        if seed==SEEDS[0]:
            report['control']=train(bundle,seed,ctrl,False)
            print('control reproduced',flush=True)
        r=train(bundle,seed,ctrl,True)
        if seed==SEEDS[0]:
            assert r['schedule']==report['control']['schedule']
        report['variants'][str(seed)]=r
        print(seed,r,flush=True)
    FIT.write_text(json.dumps(report,indent=2)+'\n')
