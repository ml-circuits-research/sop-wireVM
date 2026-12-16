"""Two ways to label the same tree of actions. No terminal information in features."""
from time import perf_counter
import json
import numpy as np
import torch
from torch.nn import functional as F
from collect import HERE,STORAGE,PROTOCOL,load,q
from wirevm.tools.acquisition import Acquisition

ARMS = ('immediate','path')
SEED = 731
PASSES = 12
BATCH = 256


def credit(nodes):
    out = [None]*len(nodes)
    for i in reversed(range(len(nodes))):
        order,prior,steps = nodes[i]
        exact = {j for j,v in enumerate(steps) if v[3]}
        active,viable = set(),set()
        for j,(_,role,_,_,child,event) in enumerate(steps):
            if child>=0:
                assert child>i and event>=0 and role and nodes[child][0][:-1]==order
                active.add(j)
                if 0 not in out[child][1]:
                    viable.add(j)
        assert len(exact)<=1 and 0 not in exact
        out[i] = (exact or active or {0},exact or viable or {0})
    return out


def examples(groups):
    settings,events = [],[]
    lengths = []
    for _,_,_,nodes in groups:
        for pair,(_,_,steps) in zip(credit(nodes),nodes,strict=True):
            lengths.append(len(steps))
            for j,move in enumerate(steps):
                settings.append([float(j in ok)/len(ok) for ok in pair])
                events.append(move[5])
    return torch.tensor(settings),torch.tensor(events,dtype=torch.float32),lengths


def packing(counts):
    sizes = torch.tensor(counts)
    col = torch.arange(int(sizes.max()))
    mask = col[None,:] < sizes[:,None]
    idx = (sizes.cumsum(0)-sizes)[:,None]+col[None,:]
    return idx.masked_fill(~mask,0),mask


def fit(raw,idx,mask,target,events,label):
    torch.manual_seed(SEED)
    model = Acquisition(raw.shape[1])
    model.prepare(raw)
    model.to(idx.device)
    optim = torch.optim.AdamW(model.parameters(),lr=.002)
    x = raw.to(idx.device)
    labels = target.to(idx.device)
    observed = events.to(idx.device)
    losses = []
    start = perf_counter()
    for epoch in range(PASSES):
        total = torch.zeros(2,device=x.device)
        for subset in torch.randperm(len(idx)).split(BATCH):
            b = subset.to(x.device)
            k,m = idx[b],mask[b]
            rating,forecast = model(x[k],m)
            policy = -(labels[k]*rating.log_softmax(1).masked_fill(~m,0)).sum(1).mean()
            public = (observed[k]>=0)&m
            cost = F.binary_cross_entropy_with_logits(forecast,observed[k].clamp_min(0),reduction='none')
            loss = (cost*public).sum()/public.sum().clamp_min(1)
            optim.zero_grad(set_to_none=True)
            (policy+loss).backward()
            optim.step()
            total += torch.stack((policy.detach(),loss.detach()))*len(subset)
        losses.append([round(v/len(idx),6) for v in total.tolist()])
        print(label,epoch+1,losses[-1],round(perf_counter()-start,2),flush=True)
    assert np.isfinite(losses).all()
    path = STORAGE/(label+'.npz')
    model.cpu().eval().save(path)
    reloaded = Acquisition.load(path)
    assert all(torch.equal(a,b) for a,b in zip(model.state_dict().values(),reloaded.state_dict().values(),strict=True))
    return dict(losses=losses,bytes=path.stat().st_size,sha256=q.sha(path.read_bytes()),
                parameters=sum(p.numel() for p in model.parameters()))


if __name__=='__main__':
    torch.set_num_threads(2)
    raw,groups = load('train')
    target,events,counts = examples(groups)
    assert len(raw)==len(target)
    diff = 0
    for *_,nodes in groups:
        diff += sum(a!=b for a,b in credit(nodes))
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    idx,mask = (x.to(device) for x in packing(counts))
    event = events[events>=0]
    report = dict(protocol=PROTOCOL,train=q.sha((HERE/'train.json').read_bytes()),seed=SEED,
                  device=torch.cuda.get_device_name(0) if device=='cuda' else device,
                  batch=BATCH,passes=PASSES,positions=len(idx),different=diff,
                  supported=len(event),changes=int(event.sum()),constant=float(event.mean()))
    print(report,flush=True)
    for i,label in enumerate(ARMS):
        report[label] = fit(torch.from_numpy(raw),idx,mask,target[:,i],events,label)
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
