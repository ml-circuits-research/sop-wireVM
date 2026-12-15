"""Only observed dialogue inputs differ between the two matched fits."""
import json
from time import monotonic
import numpy as np
import torch

from acquisition import HERE,OUT,PLAN,ARMS,HELD,load,sha
from wirevm.tools.disclosure import Disclosure

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
SEED = 3101


def dataset(split):
    path = OUT/(split+'.npz')
    info = load(HERE/(split+'.json'))
    assert info['protocol']==PLAN and info['sha256']==sha(path.read_bytes())
    with np.load(path,allow_pickle=False) as z:
        assert split=='train' or not z['labels'].size
        return {k:torch.as_tensor(v,device=DEVICE) for k,v in z.items()}


def batch(x,ix):
    role = x['queries'][ix].long()
    return (x['desc'][role],x['meta'][role],x['steps'][ix],x['history'][ix],x['links'][ix]),role!=0


def train(x,arm,*,destination=OUT):
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    net = Disclosure()
    initial = sha(b''.join(p.detach().numpy().tobytes() for p in net.parameters()))
    net.to(DEVICE)
    opt = torch.optim.AdamW(net.parameters(),lr=.002)
    start = monotonic()
    losses = []
    for epoch in range(12):
        total = torch.zeros((),device=DEVICE)
        groups = torch.tensor(rng.permutation(len(x['queries'])),device=DEVICE).split(128)
        for ix in groups:
            opt.zero_grad(set_to_none=True)
            inputs,mask = batch(x,ix)
            logits = net(*inputs,context=arm=='prefix')
            loss = net.objective(logits,mask,x['labels'][ix])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            total += loss.detach()
        losses.append(round(total.item()/len(groups),6))
        assert np.isfinite(losses[-1])
        print(arm,epoch+1,losses[-1],round(monotonic()-start,2),flush=True)
    path = destination/(arm+'.npz')
    np.savez_compressed(path,**{k:t.cpu().numpy() for k,t in net.state_dict().items()})
    with np.load(path,allow_pickle=False) as pkg:
        fresh = Disclosure()
        fresh.load_state_dict({k:torch.from_numpy(v) for k,v in pkg.items()})
        assert all(torch.equal(a.cpu(),b) for a,b in zip(net.parameters(),fresh.parameters(),strict=True))
    return fresh.to(DEVICE).eval(),dict(initial=initial,params=sum(p.numel() for p in net.parameters()),
               updates=len(groups)*len(losses),loss=losses,seconds=round(monotonic()-start,2),
               sha256=sha(path.read_bytes()),bytes=path.stat().st_size)


@torch.inference_mode()
def predict(split,models):
    x = dataset(split)
    decisions = []
    for ix in torch.arange(len(x['queries']),device=DEVICE).split(128):
        inputs,valid = batch(x,ix)
        predictions = []
        for arm in ARMS:
            model = models[arm]
            scores = model(*inputs,context=arm=='prefix')
            assert torch.isfinite(scores).all()
            predictions.append(model.pick(scores,valid))
        decisions.extend(torch.stack(predictions,1).tolist())
    path = OUT/(split+'-rank.json')
    path.write_text(json.dumps(decisions,separators=(',',':')))
    print('frozen',split,len(decisions),flush=True)
    return dict(sha256=sha(path.read_bytes()),source=load(HERE/(split+'.json'))['sha256'])


if __name__=='__main__':
    x = dataset('train')
    models,records = {},{}
    for name in ARMS:
        models[name],records[name] = train(x,name)
    assert len({v['initial'] for v in records.values()})==1
    result = dict(protocol=PLAN,seed=SEED,device=DEVICE,models=records,training=load(HERE/'train.json')['sha256'],
                  frozen={s:predict(s,models) for s in HELD})
    (HERE/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
