"""Same complete proposals, fit order, initialization and loss in both arms."""
import json
from time import perf_counter
import numpy as np
import torch
from torch.nn import functional as F

from pack_transitions import HERE,STORE,PLAN,q,arrays
from wirevm.tools.joint_transition import TransitionScorer

ARMS = ('serial','scores','joint')
PASSES = 12
SEED = 731
BATCH = 512


def tensors(data):
    x = torch.from_numpy(data['features'])
    offsets = torch.from_numpy(data['steps'])
    lengths = offsets.diff()
    assert offsets[0]==0 and offsets[-1]==len(x) and lengths.min()>0
    slots = torch.arange(int(lengths.max()))
    mask = slots[None,:]<lengths[:,None]
    idx = (offsets[:-1,None]+slots[None,:]).masked_fill(~mask,0)
    return x,x[idx],mask


def fit(name,raw,x,mask,target,width):
    torch.manual_seed(SEED)
    model = TransitionScorer(raw.shape[1])
    model.prepare(raw,width)
    update = torch.optim.AdamW(model.parameters(),lr=.002)
    n = len(x)
    losses = []
    start = perf_counter()
    model.train()
    for epoch in range(PASSES):
        total = 0.
        for batch in torch.randperm(n).split(BATCH):
            scores = model(x[batch],mask[batch])
            y = target[batch]
            cost = F.cross_entropy(scores,y)
            if not torch.isfinite(cost):
                raise RuntimeError('invalid target or divergence')
            total += float(cost.detach())*len(y)
            update.zero_grad(set_to_none=True)
            cost.backward()
            update.step()
        losses.append(round(total/n,7))
        print(name,epoch+1,losses[-1],round(perf_counter()-start,2),flush=True)
    path = STORE/(name+'.npz')
    model.eval().save(path)
    recovered = TransitionScorer.load(path)
    with torch.inference_mode():
        for b in torch.arange(len(x)).split(2048):
            assert torch.equal(model(x[b],mask[b]),recovered(x[b],mask[b]))
    return dict(features=int(width),parameters=sum(p.numel() for p in model.parameters()),loss=losses,
                sha256=q.sha(path.read_bytes()),bytes=path.stat().st_size)


def fitted():
    report = q.load(HERE/'fit.json')
    assert report['protocol']==PLAN and report['train']==q.sha((HERE/'train.json').read_bytes())
    for name in ARMS[1:]:
        path = STORE/(name+'.npz')
        assert q.sha(path.read_bytes())==report[name]['sha256']
        yield TransitionScorer.load(path)


if __name__=='__main__':
    torch.set_num_threads(2)
    data,rows = arrays('train')
    raw,x,mask = tensors(data)
    y = torch.tensor([i for _,turns in rows for i in turns])
    assert len(x)==len(y)==164982 and (y!=0).sum()==50623
    report = dict(protocol=PLAN,train=q.sha((HERE/'train.json').read_bytes()),seed=SEED,
                  steps=len(y),wait=int((y==0).sum()),missing=int((y==1).sum()),available=int((y>=2).sum()))
    print(report,flush=True)
    for arm,width in zip(ARMS[1:],(data['width'].item(),x.shape[-1])):
        report[arm] = fit(arm,raw,x,mask,y,width)
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
