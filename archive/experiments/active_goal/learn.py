"""Identical initial networks with and without access to completed exchanges."""
import json
from time import monotonic
import numpy as np
import torch
from paths import HERE,OUT,PLAN,sha,panel
from wirevm.tools.active_goal import Continuity

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
VIEWS = ('current','history')
HELD = ('dev','test','soda')


def train(points,samples,target,name):
    torch.manual_seed(3101)
    rng = np.random.default_rng(3101)
    net = Continuity()
    first = sha(b''.join(p.detach().numpy().tobytes() for p in net.parameters()))
    net.to(DEVICE)
    opt = torch.optim.AdamW(net.parameters(),lr=.002)
    losses = []
    start = monotonic()
    for epoch in range(12):
        total = torch.zeros((),device=DEVICE)
        batches = torch.tensor(rng.permutation(len(samples)),device=DEVICE).split(128)
        for rows in batches:
            opt.zero_grad(set_to_none=True)
            x = net(samples[rows],points,context=name=='history')
            loss = torch.nn.functional.binary_cross_entropy_with_logits(x,target[rows])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            total += loss.detach()*len(rows)
        losses.append(round(total.item()/len(samples),6))
        print(name,epoch+1,losses[-1],round(monotonic()-start,1),flush=True)
    seconds = round(monotonic()-start,2)
    assert np.isfinite(losses).all()
    path = OUT/(name+'.npz')
    np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in net.state_dict().items()})
    fresh = Continuity.load(path)
    assert all(torch.equal(a,b.cpu()) for a,b in zip(fresh.parameters(),net.parameters(),strict=True))
    return dict(params=sum(p.numel() for p in net.parameters()),initial=first,loss=losses,
                seconds=seconds,updates=len(batches)*12,sha256=sha(path.read_bytes()),bytes=path.stat().st_size)


def fit():
    points,views,info = panel('train')
    samples = torch.as_tensor(np.concatenate(list(views.values())),device=DEVICE).long()
    y = torch.zeros(len(samples),device=DEVICE)
    y[:len(views['native'])] = 1.
    data = torch.from_numpy(points).to(DEVICE)
    print(info['sizes'],flush=True)
    fits = {m:train(data,samples,y,m) for m in VIEWS}
    assert len({v['initial'] for v in fits.values()})==1
    return dict(models=fits,train=info['sizes'],panel=sha(json.dumps(info).encode()),device=DEVICE,protocol=PLAN)


@torch.inference_mode()
def freeze(meta):
    # CPU and equal prefix lengths in matched comparisons prevent device-dependent tie breaking.
    nets = [Continuity.load(OUT/(m+'.npz')) for m in VIEWS]
    results = {}
    for split in HELD:
        points,views,info = panel(split)
        pts = torch.from_numpy(points)
        outputs = {}
        for kind,seq in views.items():
            blocks = []
            for rows in torch.from_numpy(seq).long().split(128):
                blocks.append(torch.stack([net(rows,pts,context=m=='history') for m,net in zip(VIEWS,nets)],1))
            outputs[kind] = torch.cat(blocks).numpy()
        if 'pairs' in info:
            pairs = np.asarray(info['pairs'])
            outputs['pairs'] = pairs
            # Each input message is now compared with the very same message in a foreign context.
            native = outputs['native'][pairs,0]
            swapped = outputs['exchange'][:,0].reshape(-1,2)[:,::-1]
            assert np.allclose(native,swapped,rtol=0,atol=1.e-5)
        path = OUT/(split+'-membership.npz')
        np.savez(path,**outputs)
        results[split] = dict(population=info['population'],panel=sha(json.dumps(info).encode()),
                              sha256=sha(path.read_bytes()))
        print(split,results[split],flush=True)
    meta['held'] = results


if __name__=='__main__':
    torch.set_num_threads(1)
    meta = fit()
    freeze(meta)
    (HERE/'fit.json').write_text(json.dumps(meta,indent=2)+'\n')
