"""Estimate what remains after a reply, with and without the comparison to the last frame."""
import json
from time import perf_counter
import numpy as np
import torch

from prepare_pending import HERE,STORE,PLAN,q
from wirevm.tools.pending_fields import Remaining

MODES=('current','change')
SEEDS=(731,732,733)


def inputs():
    meta=q.load(HERE/'training.json')
    assert meta['plan']==PLAN
    path=STORE/'training.npy'
    assert q.sha(path.read_bytes())==meta['features']
    raw=(STORE/'training.json').read_bytes()
    assert q.sha(raw)==meta['labels']
    data=json.loads(raw)
    assert len(data)==meta['messages']
    length,y=np.array([r[-2:] for r in data]).T.copy()
    assert ((y>=0)&(y<(1<<length)-1)).all()
    return np.load(path,allow_pickle=False),length,y,meta


def fit(data,mode,seed,meta):
    start=perf_counter()
    x,length,y=data
    torch.manual_seed(seed)
    net=Remaining(meta['width'],meta['boundary'],mode=='change')
    initial=q.sha(b''.join(t.detach().numpy().tobytes() for t in net.parameters()))
    net.to(x.device)
    net.prepare(x[torch.arange(3,device=x.device)<length[:,None]])
    rng=np.random.default_rng(seed)
    update=torch.optim.AdamW(net.parameters(),lr=.002)
    losses=[]
    steps=0
    for epoch in range(12):
        total=torch.zeros((),device=x.device)
        for ids in torch.as_tensor(rng.permutation(len(y)),device=x.device).split(256):
            logits=net(x[ids],length[ids])
            cost=torch.nn.functional.cross_entropy(logits,y[ids])
            update.zero_grad(set_to_none=True)
            cost.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            update.step()
            total+=cost.detach()*len(ids)
            steps+=1
        losses.append(round(total.item()/len(y),7))
        assert np.isfinite(losses[-1])
    path=STORE/f'{mode}-{seed}.npz'
    net.cpu().eval().save(path)
    saved=Remaining.load(path)
    assert all(torch.equal(a,b) for a,b in zip(net.state_dict().values(),saved.state_dict().values(),strict=True))
    print(mode,seed,losses[0],losses[-1],flush=True)
    return dict(initial=initial,loss=losses,file=path.name,sha256=q.sha(path.read_bytes()),
                parameters=sum(p.numel() for p in net.parameters()),updates=steps,bytes=path.stat().st_size,
                seconds=round(perf_counter()-start,3))


def models():
    meta=q.load(HERE/'fit.json')
    assert meta['plan']==PLAN and meta['training']==q.sha((HERE/'training.json').read_bytes())
    out={}
    for mode in MODES:
        out[mode]=[]
        for seed in SEEDS:
            record=meta[mode][str(seed)]
            path=STORE/record['file']
            assert q.sha(path.read_bytes())==record['sha256']
            out[mode].append(Remaining.load(path))
    return out


if __name__=='__main__':
    torch.set_num_threads(1)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    *rows,meta=inputs()
    data=[torch.as_tensor(r,device=device) for r in rows]
    report=dict(plan=PLAN,training=q.sha((HERE/'training.json').read_bytes()),
                device=torch.cuda.get_device_name(0) if device=='cuda' else device)
    for mode in MODES:
        report[mode]={str(seed):fit(data,mode,seed,meta) for seed in SEEDS}
    assert all(report['current'][str(s)]['initial']==report['change'][str(s)]['initial'] for s in SEEDS)
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
