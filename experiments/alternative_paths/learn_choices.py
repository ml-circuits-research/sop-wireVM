"""Fit both policies from the same training histories and the same observed signals."""
from dataclasses import dataclass
import json
from time import perf_counter

import numpy as np
import torch

from ceiling import HERE, STORE, q
from fit import OBS,SEEDS
from fold_arguments import DESIGN
from wirevm.tools.conditional_action import ConditionalAction

BATCH = 512
MODES = ('single','both')
NAMES = ('previous',)+tuple(f'{m}_{s}' for m in MODES for s in SEEDS)
GROUPS = ([0],)+tuple([NAMES.index(f'{m}_{s}') for s in SEEDS] for m in MODES)


@dataclass
class Examples:
    points: torch.Tensor
    features: torch.Tensor
    ids: torch.Tensor
    mask: torch.Tensor

    def inputs(self,ids):
        return self.points[ids],self.features[self.ids[ids]],self.mask[ids]


def assemble(split,records,raw,offsets,evidence,device):
    ref = q.load(HERE.parent/'first_operation'/('social.json' if split=='soda' else split+'.json'))
    path = STORE.parent/'first-operation'/(split+'.npz')
    assert q.sha(path.read_bytes())==ref['sha256']
    positions = [(uid,2*i) for uid,turns in records for i in range(len(turns))]
    assert q.sha(json.dumps(positions).encode())==ref['keys']
    with np.load(path,allow_pickle=False) as data:
        current = data['series'][:,:,1]
        valid = np.arange(current.shape[1])<np.array([len(a) for _,a in records])[:,None]
        assert np.array_equal(current>0,valid)
        points = data['points'][current[valid]]
    assert len(raw)==len(evidence)==offsets[-1] and len(points)==len(offsets)-1
    assert raw.shape[1]==70 and evidence.shape[1]==21
    lengths = np.diff(offsets)
    cols = np.arange(lengths.max())
    mask = cols<lengths[:,None]
    indices = np.where(mask,offsets[:-1,None]+cols,0)
    features = np.concatenate((raw,evidence),axis=1)
    assert np.array_equal(raw[:,0],(evidence[:,1]+evidence[:,2]))
    return Examples(*(torch.from_numpy(a).to(device) for a in (points,features,indices,mask)))


def training(device):
    meta = q.load(HERE/'training.json')
    assert meta['protocol']==DESIGN and meta['folds']==q.sha((HERE/'folds.json').read_bytes())
    path = STORE/'train.npz'
    assert q.sha(path.read_bytes())==meta['sha256']
    source = q.load(HERE.parent/'observed_history/fit.json')
    assert source['inputs']==q.sha((OBS/'train.npz').read_bytes())==meta['parent']
    assert source['targets']==q.sha((OBS/'targets.json').read_bytes())
    rows = q.load(OBS/'targets.json')
    with np.load(path,allow_pickle=False) as data, np.load(OBS/'train.npz',allow_pickle=False) as raw:
        assert data['lengths'].tolist()==[len(a) for _,a in rows]
        goals = data['goals']
        dataset = assemble('train',rows,raw['features'],raw['steps'],data['features'],device)
    assert goals.shape==(164982,2)
    return dataset,torch.from_numpy(goals).to(device)


def fit(data,targets,seed,mode):
    torch.manual_seed(seed)
    model = ConditionalAction(data.features.shape[1],mode=='both')
    initial = q.sha(b''.join(v.detach().numpy().tobytes() for v in model.parameters()))
    model.to(targets.device)
    model.prepare(data.features)
    rng = np.random.default_rng(seed)
    optimizer = torch.optim.AdamW(model.parameters(),lr=.002)
    start = perf_counter()
    stats = []
    for i in range(12):
        total = torch.zeros((),device=targets.device)
        batches = torch.as_tensor(rng.permutation(len(targets)),device=targets.device).split(BATCH)
        for ids in batches:
            logits = model(*data.inputs(ids))
            cost = model.loss(*logits,targets[ids])
            optimizer.zero_grad(set_to_none=True)
            cost.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            optimizer.step()
            total+=cost.detach()*len(ids)
        value = round(total.item()/len(targets),7)
        assert np.isfinite(value)
        stats.append(value)
        print(mode,seed,i+1,value,round(perf_counter()-start,1),flush=True)
    out = STORE/f'{mode}-{seed}.npz'
    model.eval().save(out)
    loaded = ConditionalAction.load(out)
    assert loaded.both==model.both
    assert all(torch.equal(v.cpu(),loaded.state_dict()[k]) for k,v in model.state_dict().items())
    return dict(initial=initial,parameters=sum(p.numel() for p in model.parameters()),
                loss=stats,seconds=round(perf_counter()-start,2),updates=len(batches)*12,
                file=out.name,bytes=out.stat().st_size,sha256=q.sha(out.read_bytes()))


def networks():
    meta = q.load(HERE/'fit.json')
    assert meta['protocol']==DESIGN and meta['order']==list(NAMES)
    assert meta['training']==q.sha((HERE/'training.json').read_bytes())
    for name in NAMES[1:]:
        cfg = meta['fits'][name]
        path = STORE/cfg['file']
        assert cfg['sha256']==q.sha(path.read_bytes())
        yield ConditionalAction.load(path)


if __name__=='__main__':
    torch.set_num_threads(1)
    data,targets = training('cuda')
    report = dict(protocol=DESIGN,training=q.sha((HERE/'training.json').read_bytes()),order=NAMES,
                  device=torch.cuda.get_device_name(),torch=str(torch.__version__),batch=BATCH,fits={})
    for seed in SEEDS:
        pair = []
        for mode in MODES:
            row = fit(data,targets,seed,mode)
            report['fits'][f'{mode}_{seed}'] = row
            pair.append(row['initial'])
            (STORE/'fits.json').write_text(json.dumps(report,indent=2)+'\n')
        assert pair[0]==pair[1]
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
