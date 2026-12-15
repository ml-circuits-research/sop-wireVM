"""Train once in length buckets, using the final weights for inference."""
from time import monotonic
import json
import torch
import numpy as np
from pack_sources import OUT, HERE, PLAN, sha, load
from wirevm.tools.address_model import AddressModel, marginal

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
SEED = 3101


def tensors(data):
    return {k:torch.as_tensor(v,device=DEVICE) for k,v in data.items()}


def batches(index, rng=None):
    sizes = np.maximum(1,(index[:,1]+31)//32)
    groups = []
    for bucket in np.unique(sizes):
        ids = np.flatnonzero(sizes==bucket)
        if rng is not None:
            rng.shuffle(ids)
        groups.extend((int(bucket*32),ids[i:i+128]) for i in range(0,len(ids),128))
    if rng is not None:
        rng.shuffle(groups)
    return groups


def gather(data, ids, width):
    base, length, query, now = data['index'][ids].unbind(-1)
    pos = torch.arange(width,device=base.device)[None,:]
    padded = pos>=length[:,None]
    addr = (base[:,None]+pos).masked_fill(padded,0)
    tokens = data['tokens'][addr].masked_fill(padded.unsqueeze(2),0)
    return tokens, data['queries'][query.long()], now


def train(subset=None, destination=OUT):
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    path = OUT/'pack.npz'
    meta = load(HERE/'pack.json')
    assert meta['protocol']==PLAN and sha(path.read_bytes())==meta['sha256']
    with np.load(path,allow_pickle=False) as batch:
        index = batch['index']
        data = tensors(batch)
        if subset is not None:
            index = index[subset]
            selected = torch.as_tensor(subset,device=DEVICE)
            for key in ('index','labels'):
                data[key] = data[key][selected]
    model = AddressModel().to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(),lr=.002)
    report = dict(protocol=PLAN,pack=meta['sha256'],device=DEVICE,seed=SEED,
                  parameters=sum(p.numel() for p in model.parameters()),loss=[],seconds=[])
    print(report,flush=True)
    for step in range(12):
        total = torch.tensor(0.,device=DEVICE)
        t = monotonic()
        for width, rows in batches(index,rng):
            ids = torch.as_tensor(rows,device=DEVICE)
            logits = model(*gather(data,ids,width))
            loss = marginal(logits,data['labels'][ids],width)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            total += loss.detach()*len(rows)
        value = total.item()/len(index)
        assert np.isfinite(value)
        report['loss'].append(round(value,6))
        report['seconds'].append(round(monotonic()-t,2))
        print(step+1,report['loss'][-1],report['seconds'][-1],flush=True)
    path = destination/'addresses.npz'
    np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in model.state_dict().items()})
    report.update(sha256=sha(path.read_bytes()),bytes=path.stat().st_size)
    return report


if __name__=='__main__':
    (HERE/'fit.json').write_text(json.dumps(train(),indent=2)+'\n')
