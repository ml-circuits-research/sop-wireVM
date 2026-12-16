"""Paired fits on a common sequence of observations. All labels come from operation logs."""
from dataclasses import dataclass
import json
from time import perf_counter
import numpy as np
import torch

from menus import HERE, STORE, q
from risk_replay import STORE as OBS
from wirevm.tools.operation_forecast import OperationForecast

DESIGN = q.sha((HERE/'protocol.md').read_bytes())
ARMS = ('current','history','anticipation')
SEEDS = (731,732,733)
BATCH = 128
PASSES = 12


@dataclass
class Dataset:
    points: torch.Tensor
    step: torch.Tensor
    features: torch.Tensor
    mask: torch.Tensor
    labels: torch.Tensor

    def inputs(self, ids):
        return self.points[self.step[ids]], self.features[ids], self.mask[ids]


def assemble(split, records, matrix, device):
    """Use only the current user point. Mask padding and verify the exact dialogue order."""
    ref = q.load(HERE.parent/'first_operation'/('social.json' if split=='soda' else split+'.json'))
    path = STORE.parent/'first-operation'/(split+'.npz')
    assert q.sha(path.read_bytes())==ref['sha256']
    with np.load(path,allow_pickle=False) as data:
        ids = data['series'][:,:,1].astype(np.int64)
        points = torch.from_numpy(data['points'])
        assert split=='train' or (data['targets']==-100).all()
    locations = [(uid,2*j) for uid,series in records for j in range(len(series))]
    assert q.sha(json.dumps(locations).encode())==ref['keys']
    lengths = np.array([len(series) for uid,series in records])
    valid = np.arange(ids.shape[1])<lengths[:,None]
    assert np.array_equal(valid,ids!=0)
    labeled = split=='train'
    y = np.full(ids.shape,-100,np.int64)
    if labeled:
        y[valid] = [v for _,series in records for v in series]
    counts = np.diff(matrix['steps'])
    assert len(counts)==len(locations) and counts.min()>0
    slots = np.arange(int(counts.max()))
    mask = np.zeros((*ids.shape,len(slots)),bool)
    mask[valid] = slots<counts[:,None]
    x = np.zeros((*mask.shape,matrix['features'].shape[-1]),np.float32)
    x[mask] = matrix['features']
    if labeled:
        i,j = np.where(y>=2)
        assert (x[i,j,y[i,j]-2,0]==1).all()
    return Dataset(points.to(device),*(torch.from_numpy(a).to(device) for a in (ids,x,mask,y)))


def training(device):
    ref = q.load(HERE.parent/'observed_history'/'fit.json')
    for name,key in [('train.npz','inputs'),('targets.json','targets')]:
        assert q.sha((OBS/name).read_bytes())==ref[key]
    rows = q.load(OBS/'targets.json')
    with np.load(OBS/'train.npz',allow_pickle=False) as z:
        matrix = {'features':z['features'],'steps':z['steps']}
    raw = torch.from_numpy(matrix['features'])
    dataset = assemble('train',rows,matrix,device)
    n = dataset.labels
    counts = [int((n==0).sum()),int((n==1).sum()),int((n>=2).sum())]
    assert counts==[ref[k] for k in ('waits','absent','available')]
    return raw,dataset,dict(turns=sum(counts),counts=counts,paths=len(rows),alternatives=len(raw),
                            points=q.load(HERE.parent/'first_operation'/'train.json')['sha256'],
                            menus=ref['inputs'],labels=ref['targets'])


def fit(raw,data,mode,seed,device,destination=STORE):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = OperationForecast(raw.shape[1],mode!='current')
    net.prepare(raw)
    initial = q.sha(b''.join(v.detach().numpy().tobytes() for v in net.parameters()))
    net.to(device)
    opt = torch.optim.AdamW(net.parameters(),lr=.002)
    losses = []
    start = perf_counter()
    for epoch in range(PASSES):
        total = torch.zeros((),device=device)
        batches = torch.tensor(rng.permutation(len(data.labels)),device=device).split(BATCH)
        for ids in batches:
            opt.zero_grad(set_to_none=True)
            out,prior,_ = net.step(*data.inputs(ids))
            loss = net.loss(out,prior,data.labels[ids],mode=='anticipation')
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            total += loss.detach()
        value = round(total.item()/len(batches),7)
        assert np.isfinite(value)
        losses.append(value)
        print(seed,mode,epoch+1,value,round(perf_counter()-start,1),flush=True)
    path = destination/f'{mode}-{seed}.npz'
    net.eval().save(path)
    copy = OperationForecast.load(path)
    assert all(torch.equal(a.cpu(),b) for a,b in zip(net.parameters(),copy.parameters(),strict=True))
    return dict(initial=initial,parameters=sum(p.numel() for p in net.parameters()),losses=losses,
                seconds=round(perf_counter()-start,2),updates=len(batches)*PASSES,
                file=path.name,bytes=path.stat().st_size,sha256=q.sha(path.read_bytes()))


if __name__=='__main__':
    torch.set_num_threads(1)
    device = torch.device('cuda')
    raw,data,source = training(device)
    result = dict(protocol=DESIGN,source=source,device=torch.cuda.get_device_name(),torch=str(torch.__version__),
                  batch=BATCH,passes=PASSES,seeds=SEEDS,models={})
    for seed in SEEDS:
        models = {mode:fit(raw,data,mode,seed,device) for mode in ARMS}
        assert len({m['initial'] for m in models.values()})==1
        result['models'][seed]=models
        (STORE/'training.json').write_text(json.dumps(result,indent=2)+'\n')
    (HERE/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
