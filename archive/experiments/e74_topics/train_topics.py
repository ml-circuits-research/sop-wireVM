"""Single CPU fit. No held-out labels enter the model, calibration or response inventory."""
from collections import Counter
import numpy as np
import csv,hashlib,io,json,sys
from wirevm.tools import grounded_reaction as tool
from event_data import HERE,STORE,SIGN


def load(a,b):
    out = {k:[] for k in ('ids','bounds','labels','eligible','multiple')}
    offset = 0
    for i in range(a,b):
        with np.load(STORE/f'matrix-{i:04}.npz') as z:
            for k in out:
                out[k].append(z[k][:-1]+offset if k=='bounds' else z[k])
            offset += len(z['ids'])
    out = {k:np.concatenate(v) for k,v in out.items()}
    out['bounds'] = np.r_[out['bounds'],offset]
    return out


def fit(x):
    import torch
    torch.set_num_threads(1)
    torch.manual_seed(74001)
    torch.use_deterministic_algorithms(True)
    ids = torch.tensor(x['ids'],dtype=torch.long)
    labels = torch.tensor(x['labels'])
    bounds = torch.tensor(x['bounds'])
    net = torch.nn.EmbeddingBag(tool.SPACE,len(SIGN),mode='sum',_weight=torch.zeros(tool.SPACE,len(SIGN)))
    optimizer = torch.optim.AdamW(net.parameters(),lr=0.02)
    logs = []
    for epoch in range(8):
        total = 0.
        for ix in torch.randperm(len(labels)).split(1024):
            sizes = bounds[ix+1]-bounds[ix]
            start = sizes.cumsum(0)-sizes
            at = (bounds[ix]-start).repeat_interleave(sizes)+torch.arange(sizes.sum())
            raw = net(ids[at],start)
            loss = torch.nn.functional.cross_entropy(raw,labels[ix])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item()*len(ix)
        logs.append(total/len(labels))
        print(epoch+1,logs[-1],flush=True)
    return net.weight.detach().numpy().astype(np.float16),logs


def probabilities(x,table):
    # Accumulate the same float16 weights as the runtime in FP64.
    z = np.add.reduceat(table[x['ids']],x['bounds'][:-1],axis=0,dtype=np.float64)
    weights = np.exp(z-z.max(axis=1,keepdims=True))
    return weights/weights.sum(axis=1,keepdims=True)


def decide(p,x,f,minimum=None):
    eligible = x['eligible'] & (x['multiple'] if SIGN[f]=='neutral' else True)
    truth = x['labels']==f
    # The largest reaction probability competes with abstention via its fitted cutoff.
    winner = p[:,1:].argmax(axis=1)+1
    scores = p[:,f]
    group = eligible & (winner==f)
    if minimum is None:
        at = np.flatnonzero(group)
        at = at[np.argsort(-scores[at],kind='stable')]
        minimum = 2.
        if len(at) and truth[at].any():
            end = np.flatnonzero(np.r_[np.diff(scores[at])!=0,True])
            tp = truth[at].cumsum()[end]
            f1 = 2*tp/((truth&eligible).sum()+end+1)
            minimum = float(scores[at[end[f1.argmax()]]])
    pick = group & (scores>=minimum)
    yes = int((truth & pick).sum())
    return dict(cut=float(minimum),eligible=int(eligible.sum()),references=int((eligible&truth).sum()),
                selected=int(pick.sum()),same=yes,precision=yes/max(int(pick.sum()),1),
                recall=yes/max(int((truth&eligible).sum()),1))


def measure(x,table,cuts=None):
    prob=probabilities(x,table)
    return {name:decide(prob,x,i,None if cuts is None else cuts[i-1]) for i,name in enumerate(SIGN[1:],1)}


def main():
    data = load(0,100)
    assert len(data['labels'])==214156
    table,loss = fit(data)
    dev = load(100,120)
    assert len(dev['labels'])==488980
    calibrated = measure(dev,table)
    with (HERE/'evidence.csv').open() as f:
        rows = sorted(csv.DictReader(f),key=lambda r:-int(r['linked']))
    path = HERE/'reaction.npz'
    np.savez_compressed(path,binding_weights=table,binding_signs=np.array(SIGN[1:]),
                        binding_limits=np.array([c['cut'] for c in calibrated.values()]),
                        binding_intros=np.array([[r['family'],r['prefix']] for r in rows]))
    summary = dict(training=len(data['labels']),loss=loss,calibration=calibrated,size=path.stat().st_size,
                   sha=hashlib.sha256(path.read_bytes()).hexdigest())
    dst = HERE/'fit.json'
    if dst.exists():
        assert json.loads(dst.read_text())==summary
    dst.write_text(json.dumps(summary,indent=2)+'\n')
    print(calibrated)


if __name__=='__main__':
    if '--test' in sys.argv:
        with np.load(HERE/'reaction.npz',allow_pickle=False) as z:
            out = measure(load(120,145),z['binding_weights'],z['binding_limits'])
        (HERE/'held.json').write_text(json.dumps(out,indent=2)+'\n')
        print(out)
    else:
        main()
