"""Fit the final epoch on automatically observed argument choices. Freeze both populations."""
import json
import sys
from time import monotonic

import numpy as np
import torch
from torch.nn.functional import cross_entropy
from evidence import HERE, OUT, PLAN, load, sha, DEVICE, SPLITS
from states import observations
from wirevm.tools.revision_model import RevisionModel
from wirevm.tools.revisable_state import decide

SEED = 3101


def padded(count):
    """A zero sentinel for masking, one-based addresses for the flattened buffer."""
    ix = np.arange(max(1,int(count.max(initial=0))))[None,:]
    return np.where(ix<count[:,None],np.cumsum(count)[:,None]-count[:,None]+ix+1,0)


def tensor(x):
    return torch.as_tensor(x,device=DEVICE)


def pack(x,roles,calls):
    assert sum(roles)==len(x) and sum(calls)==len(roles)
    rows = np.pad(padded(np.asarray(roles,np.int64)),((1,0),(0,0)))
    return tensor(np.pad(x,((1,0),(0,0)))),tensor(rows),tensor(padded(np.asarray(calls,np.int64)))


def predict(net,data,ii):
    x,rows,calls = data
    rid = calls[ii]
    idx = rows[rid]
    return net(x[idx],idx!=0),rid


def train(*, alternate=False, out=OUT, here=HERE, protocol=PLAN):
    info = load(HERE/'training.json')
    path = OUT/'training.npz'
    assert info['protocol']==PLAN and sha(path.read_bytes())==info['sha256']
    with np.load(path,allow_pickle=False) as f:
        data = pack(f['x'],f['roles'],f['calls'])
        y = tensor(np.pad(f['y'],(1,0),constant_values=-100))
    views = [(data,y)]
    if alternate:
        other = load(here/'training.json')
        extra = out/'training.npz'
        assert other['protocol']==protocol and sha(extra.read_bytes())==other['sha256']
        assert all(other[k]==info[k] for k in ('roles','operations','features'))
        with np.load(extra,allow_pickle=False) as f:
            x,rows,calls = pack(f['x'],f['roles'],f['calls'])
            labels = tensor(np.pad(f['y'],(1,0),constant_values=-100))
        assert torch.equal(calls,data[2]) and rows.size(1)<=data[1].size(1)
        rows = torch.nn.functional.pad(rows,(0,data[1].size(1)-rows.size(1)))
        views.insert(0,((x,rows,calls),labels))
    torch.manual_seed(SEED)
    net = RevisionModel(info['features']).to(DEVICE)
    opt = torch.optim.AdamW(net.parameters(),lr=.002)
    meta = dict(protocol=protocol,inputs=info['sha256'],seed=SEED,features=info['features'],
                parameters=sum(p.numel() for p in net.parameters()),device=DEVICE,loss=[],seconds=[])
    if alternate:
        meta.update(alternate=other['sha256'],order=['speech','full']*6)
    for epoch in range(12):
        data,y = views[epoch%len(views)]
        start = monotonic()
        total = torch.zeros((),device=DEVICE)
        for ids in torch.randperm(len(data[2]),device=DEVICE).split(256):
            scores,rows = predict(net,data,ids)
            loss = cross_entropy(scores.flatten(0,1), y[rows].flatten(), reduction='sum')
            opt.zero_grad(set_to_none=True)
            (loss / ((rows!=0).sum())).backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            total += loss.detach()
        value = total.item()/info['roles']
        assert np.isfinite(value)
        meta['loss'].append(round(value,6))
        meta['seconds'].append(round(monotonic()-start,2))
        print(epoch+1,meta['loss'][-1],meta['seconds'][-1],flush=True)
    path = out/'state.npz'
    np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in net.state_dict().items()})
    meta.update(sha256=sha(path.read_bytes()),bytes=path.stat().st_size)
    (here/'fit.json').write_text(json.dumps(meta,indent=2)+'\n')


def load_net():
    meta = load(HERE/'fit.json')
    path = OUT/'state.npz'
    assert meta['protocol']==PLAN and sha(path.read_bytes())==meta['sha256']
    net = RevisionModel(meta['features'])
    with np.load(path,allow_pickle=False) as params:
        net.load_state_dict({k:torch.from_numpy(v) for k,v in params.items()})
    return net.eval().to(DEVICE),meta


@torch.inference_mode()
def freeze():
    net,meta = load_net()
    report = dict(protocol=PLAN,weights=meta['sha256'],held={})
    for split in SPLITS[1:]:
        rows = list(observations(split))
        x = np.asarray([a.features for _,_,g,*_ in rows for cells in g.values() for a in cells],np.float32)
        data = pack(x,[len(cells) for _,_,g,*_ in rows for cells in g.values()],
                    [len(g) for _,_,g,*_ in rows])
        scores = torch.cat([predict(net,data,ii)[0] for ii in
                            torch.arange(len(rows),device=DEVICE).split(256)]).cpu().numpy()
        locked = []
        for (key,c,g,fixed,label,unseen),s in zip(rows,scores,strict=True):
            assert label is None
            logits = {k:s[j,:len(cells)] for j,(k,cells) in enumerate(g.items())}
            item = dict(key=key,method=c.name,unseen=unseen,
                        choices={k:[a.value for a in cells if a.value is not None] for k,cells in g.items()})
            for mode,held in (('locked',fixed),('free',{})):
                picked,complete = decide(c,g,logits,held)
                values = {k:a.value for k,a in picked.items()}
                item[mode] = dict(complete=complete,values=values)
                assert all(v in item['choices'][k] for k,v in values.items())
            locked.append(item)
        raw = json.dumps(locked,separators=(',',':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        report['held'][split] = dict(sha256=sha(raw),selected=len(locked))
        print(split,report['held'][split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    {'train':train,'freeze':freeze}[sys.argv[1]]()
