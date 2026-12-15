"""Fit the likelihood of observed roles conditional on the logged method. No held labels."""
import json
from time import perf_counter
import numpy as np
import torch

from collect import HERE,PLAN,STORE,load_training,q
from wirevm.tools.assignment_model import Assignments

SEED = 149


def addresses(lengths):
    slot = np.arange(lengths.max())[None,:]
    return np.where(slot<lengths[:,None],np.cumsum(lengths)[:,None]-lengths[:,None]+slot+1,0)


def pack(data,device):
    def pad(x,fill=0):
        return torch.as_tensor(np.concatenate([np.full_like(x[:1],fill),x]),device=device)
    fields,steps,counts = data['turns'].T
    roles = torch.as_tensor(addresses(fields),device=device)
    indices = pad(addresses(data['sizes']))[roles]
    target = pad(data['targets'],-1)[roles]
    assert bool(((target<0)|(target<(indices>0).sum(2))).all())
    p = torch.as_tensor(addresses(steps),device=device)
    layers = np.repeat(steps,counts)
    links = pad(data['links'])[pad(addresses(layers))]
    assert int(indices.ne(0).sum())==len(data['x'])==len(layers)
    assert int(links.sum())==data['links'].sum()
    return pad(data['x']),indices,pad(data['anchor'])[p],p>0,links,target


def fit():
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    data = load_training()
    x,index,h,active,links,y = pack(data,device)
    torch.manual_seed(SEED)
    model = Assignments(x.size(1)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(),lr=.002)
    meta = dict(protocol=PLAN,training=q.sha((HERE/'training.json').read_bytes()),seed=SEED,
                parameters=sum(p.numel() for p in model.parameters()),device=device,
                calls=len(y),supported=int((y>=0).sum()),loss=[],seconds=[])
    print(meta,flush=True)
    for epoch in range(12):
        start = perf_counter()
        loss = torch.zeros((),device=device)
        for ids in torch.randperm(len(y),device=device).split(256):
            idx = index[ids]
            priors,cond = model(x[idx],idx>0,h[ids],active[ids],links[idx])
            targets = y[ids]
            nll = -model.likelihood(priors,cond,targets).sum()
            optimizer.zero_grad(set_to_none=True)
            (nll/(targets>=0).sum().clamp_min(1)).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            optimizer.step()
            loss += nll.detach()
        avg = float(loss)/meta['supported']
        assert np.isfinite(avg)
        meta['loss'].append(round(avg,7))
        meta['seconds'].append(round(perf_counter()-start,3))
        print(epoch+1,avg,meta['seconds'][-1],flush=True)
    path = STORE/'assignments.npz'
    model.to('cpu').eval().save(path)
    restored = Assignments.load(path)
    assert all(torch.equal(v,restored.state_dict()[k]) for k,v in model.state_dict().items())
    meta.update(sha256=q.sha(path.read_bytes()),bytes=path.stat().st_size)
    (HERE/'fit.json').write_text(json.dumps(meta,indent=2)+'\n')


def load_model():
    meta = q.load(HERE/'fit.json')
    assert meta['protocol']==PLAN and meta['training']==q.sha((HERE/'training.json').read_bytes())
    path = STORE/'assignments.npz'
    assert meta['sha256']==q.sha(path.read_bytes())
    return Assignments.load(path)


if __name__=='__main__':
    torch.set_num_threads(1)
    fit()
