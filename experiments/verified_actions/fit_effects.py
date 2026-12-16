"""Fit a portable action scorer to the consequences of the frozen menu choices."""
from hashlib import sha256
import json
from time import perf_counter

import numpy as np
import torch
from episodes import WORK, HERE
from wirevm.tools.verified_actions import Effects


def fit(contracts=False):
    torch.set_num_threads(4)
    torch.manual_seed(731)
    path=WORK/'examples.npz'
    assert sha256(path.read_bytes()).hexdigest()==json.loads((HERE/'training.json').read_text())['digest']
    with np.load(path,allow_pickle=False) as f:
        x,y=map(torch.from_numpy,(f['x'],f['y']))
    if contracts:
        x=torch.cat([x,torch.from_numpy(np.load(WORK/'signals.npy',allow_pickle=False))],1)
    start=perf_counter()
    model=Effects(x.shape[1])
    model.prepare(x)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.002)
    losses=[]
    for _ in range(12):
        total=0.
        for batch in torch.randperm(len(y)).split(1024):
            optimizer.zero_grad(set_to_none=True)
            logits=model(x[batch])
            cost=torch.nn.functional.binary_cross_entropy_with_logits(logits,y[batch])
            cost.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            optimizer.step()
            total+=cost.item()*len(batch)
        losses.append(round(total/len(y),6))
    model.eval()
    output=WORK/('contracts.npz' if contracts else 'effects.npz')
    model.save(output)
    with torch.no_grad():
        assert torch.equal(model(x[:512]),Effects.load(output)(x[:512]))
    info=dict(seconds=round(perf_counter()-start,2),seed=731,torch=torch.__version__,
              parameters=sum(p.numel() for p in model.parameters()),loss=losses,
              sha256=sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size)
    print(info,flush=True)
    if contracts:
        info['features']=sha256((WORK/'signals.npy').read_bytes()).hexdigest()
    (HERE/('contracts-fit.json' if contracts else 'fit.json')).write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    fit()
