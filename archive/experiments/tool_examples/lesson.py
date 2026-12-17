"""Train the same scorer with independent demonstrations from other training groups."""
import csv
import json
import numpy as np
import torch
from time import perf_counter
from hashlib import sha256
from reserve import WORK, HERE, STORE, read, sha, fold
from wirevm.tools.usage_examples import ExampleIndex
from wirevm.tools.verified_actions import Effects


def assemble():
    syntax,banks,_=read('train')
    indexes={(i,n):ExampleIndex(bank,n) for i,bank in enumerate(banks) for n in (5,20)}
    base=WORK/'examples.npz'
    train=json.loads((HERE.parent/'verified_actions'/'training.json').read_text())
    assert sha256(base.read_bytes()).hexdigest()==train['digest']
    with np.load(base,allow_pickle=False) as z:
        raw,y,lengths=z['x'],z['y'],z['lengths']
    evidence=[]
    keys=[]
    with (WORK/'action-labels.csv').open() as f:
        reader=csv.DictReader(f)
        for length in lengths:
            group=[next(reader) for _ in range(length)]
            uid=group[0]['dialogue']
            step=int(group[0]['step'])
            assert all(r['dialogue']==uid and int(r['step'])==step and int(r['index'])==j for j,r in enumerate(group))
            keys.append((uid,step))
            size=5 if int(sha('size'+uid),16)%2 else 20
            methods=[(r['service'],r['method']) for r in group]
            evidence.append(indexes[fold(uid),size].evidence(syntax[uid],methods))
        assert not next(reader,None)
    assert sha(json.dumps(keys))==train['keys']
    return torch.from_numpy(np.column_stack((raw,np.vstack(evidence)))),torch.from_numpy(y)


def train():
    torch.set_num_threads(4)
    torch.manual_seed(731)
    x,y=assemble()
    model=Effects(x.shape[1])
    model.prepare(x)
    opt=torch.optim.AdamW(model.parameters(),lr=.002)
    start=perf_counter()
    losses=[]
    for epoch in range(12):
        total=0.
        for idx in torch.randperm(len(y)).split(1024):
            opt.zero_grad(set_to_none=True)
            loss=torch.nn.functional.binary_cross_entropy_with_logits(model(x[idx]),y[idx])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            total+=len(idx)*loss.item()
        losses.append(round(total/len(y),6))
    model.eval()
    out=STORE/'examples.npz'
    model.save(out)
    info=dict(epochs=12,loss=losses,n=len(y),seconds=round(perf_counter()-start,2),
              parameters=sum(p.numel() for p in model.parameters()),bytes=out.stat().st_size,
              inputs=sha256(x.numpy().tobytes()).hexdigest(),sha256=sha256(out.read_bytes()).hexdigest())
    (HERE/'fit.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)


if __name__=='__main__':
    train()
