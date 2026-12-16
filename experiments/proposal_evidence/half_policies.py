"""Fit two selectors and two comparators for autonomous training paths on the other half."""
import json
import os
from pathlib import Path

import numpy as np
import torch

import fit_actions as base
import learn_meaning as meaning
from learn_meaning import c,q,ReplyBinder
from wirevm.tools.acquisition import Acquisition

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['WCD'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
FOLDS=HERE/'folds.json'


def select(name,fold,features,groups,memory,device):
    keep=[]
    lengths=[]
    targets=[]
    for uid,_,_,steps in groups:
        for length,y,*_ in steps:
            assigned=c.p.side(uid)!=fold
            keep.append(np.full(length,assigned))
            if assigned:
                lengths.append(length)
                targets.append(y)
    mask=np.concatenate(keep)
    assert len(mask)==len(features)
    return dict(positions=len(lengths),**base.fit(name,features[mask],lengths,targets,memory,device))


def compare(name,fold,x,rows,device):
    sizes=torch.tensor([r['options'] for r in rows])
    offsets=sizes.cumsum(0)-sizes
    y=torch.tensor([r['target'] for r in rows],device=device)
    use=torch.tensor([i for i,r in enumerate(rows) if c.p.side(r['dialogue'])!=fold])
    torch.manual_seed(base.SEED)
    net=ReplyBinder(x.shape[1],x.shape[1]).to(device)
    mask=torch.repeat_interleave(torch.tensor([r['fold']!=fold for r in rows]),sizes)
    net.prepare(x[mask.to(device)])
    opt=torch.optim.AdamW(net.parameters(),lr=.002)
    losses=[]
    for _ in range(base.PASSES):
        total=0.
        for b in use[torch.randperm(len(use))].split(base.BATCH):
            col=torch.arange(int(sizes[b].max()))
            valid=col<sizes[b,None]
            idx=(offsets[b,None]+col).masked_fill(~valid,0)
            scores=net(x[idx.to(device)])
            loss=torch.nn.functional.cross_entropy(scores.masked_fill(~valid.to(device),-torch.inf),y[b.to(device)])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            total+=float(loss.detach())*len(b)
        losses.append(round(total/len(use),6))
    path=STORE/(name+'.npz')
    net.cpu().eval().save(path)
    assert all(torch.equal(v,ReplyBinder.load(path).state_dict()[k]) for k,v in net.state_dict().items())
    return dict(roles=len(use),losses=losses,sha256=q.sha(path.read_bytes()))


def models(fold):
    report=q.load(FOLDS)
    assert report['design']==PLAN
    def load(kind,cls):
        name=kind+str(fold)
        path=STORE/(name+'.npz')
        assert q.sha(path.read_bytes())==report[name]['sha256']
        return cls.load(path)
    return load('actor',Acquisition),load('interpret',ReplyBinder)


if __name__=='__main__':
    torch.set_num_threads(2)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    report=dict(design=PLAN,device=torch.cuda.get_device_name(0) if device=='cuda' else device,
                seed=base.SEED,batch=base.BATCH,passes=base.PASSES,
                actions=q.sha((c.HERE/'train.json').read_bytes()),interpretation=q.sha(meaning.TRAIN.read_bytes()))
    features,groups,memory=c.load('train')
    rows=meaning.data()
    assert q.sha(meaning.MATRIX.read_bytes())==q.load(meaning.TRAIN)['digest']
    x=torch.from_numpy(np.load(meaning.MATRIX,allow_pickle=False)).to(device)
    base.STORE=STORE
    for fold in (0,1):
        actor,rank='actor'+str(fold),'interpret'+str(fold)
        report[actor]=select(actor,fold,features,groups,memory,device)
        report[rank]=compare(rank,fold,x,rows,device)
    FOLDS.write_text(json.dumps(report,indent=2)+'\n')
