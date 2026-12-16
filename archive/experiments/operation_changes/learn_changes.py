"""Train matched scorers of the offered values. No per-field parameters."""
import json
from time import monotonic
import numpy as np
import torch
from torch.nn.functional import cross_entropy

from collect_changes import PLAN, q, HERE, STORE
from wirevm.tools.revision_model import RevisionModel

SEEDS = (731,732,733)
MODES = ('pooled','relative')
from wirevm.tools.operation_changes import padded


def learn(source,seed,mode,meta):
    torch.manual_seed(seed)
    model = RevisionModel(meta['width'])
    initial = q.sha(b''.join(p.detach().numpy().tobytes() for p in model.parameters()))
    model.cuda()
    x,rows,calls,y = source
    if mode=='pooled':
        x=x.clone()
        x[:,meta['boundary']:]=0
    opt = torch.optim.AdamW(model.parameters(),lr=.002)
    stats = []
    start = monotonic()
    for epoch in range(12):
        cost = torch.zeros((),device='cuda')
        batches = torch.randperm(len(calls),device='cuda').split(256)
        for indices in batches:
            r = calls[indices]
            ix = rows[r]
            scores = model(x[ix],ix!=0)
            loss = cross_entropy(scores.flatten(0,1),y[r].flatten(),reduction='sum')
            opt.zero_grad(set_to_none=True)
            (loss/(r!=0).sum().clamp_min(1)).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            cost+=loss.detach()
        value = cost.item()/meta['roles']
        assert np.isfinite(value)
        stats.append(round(value,6))
        print(seed,mode,epoch+1,stats[-1],round(monotonic()-start,1),flush=True)
    dest = STORE/f'{mode}-{seed}.npz'
    np.savez_compressed(dest,**{k:v.detach().cpu().numpy() for k,v in model.state_dict().items()})
    return dict(initial=initial,losses=stats,seed=seed,updates=12*len(batches),file=dest.name,
                seconds=round(monotonic()-start,2),sha256=q.sha(dest.read_bytes()),
                bytes=dest.stat().st_size,parameters=sum(p.numel() for p in model.parameters()))


def models():
    meta = q.load(HERE/'training.json')
    info = q.load(HERE/'fit.json')
    assert meta['plan']==PLAN and info['training']==q.sha((HERE/'training.json').read_bytes())
    nets = []
    for mode in MODES:
        for seed in SEEDS:
            file = info['fits'][mode][str(seed)]
            path = STORE/file['file']
            assert file['sha256']==q.sha(path.read_bytes())
            model = RevisionModel(meta['width'])
            with np.load(path,allow_pickle=False) as z:
                model.load_state_dict({k:torch.from_numpy(z[k]) for k in z.files})
            nets.append(model.eval())
    return meta['boundary'],nets


if __name__=='__main__':
    torch.set_num_threads(1)
    path = STORE/'examples.npz'
    meta = q.load(HERE/'training.json')
    assert meta['plan']==PLAN and q.sha(path.read_bytes())==meta['sha256']
    with np.load(path,allow_pickle=False) as a:
        assert len(a['sizes'])==meta['roles'] and (a['sizes']>a['y']).all()
        source = tuple(torch.from_numpy(b).cuda() for b in (
            np.pad(a['x'],((1,0),(0,0))),np.pad(padded(a['sizes']),((1,0),(0,0))),
            padded(a['roles']),np.pad(a['y'],(1,0),constant_values=-100)))
    result = dict(training=q.sha((HERE/'training.json').read_bytes()),device=torch.cuda.get_device_name(),
                  torch=str(torch.__version__),fits={mode:{} for mode in MODES})
    for seed in SEEDS:
        for mode in MODES:
            result['fits'][mode][seed] = learn(source,seed,mode,meta)
        assert len({r[seed]['initial'] for r in result['fits'].values()})==1
        (STORE/'fits.json').write_text(json.dumps(result,indent=2)+'\n')
    (HERE/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
    models()
