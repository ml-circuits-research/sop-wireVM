"""Matched-budget training and frozen, target-free prediction."""
import argparse
import json
from time import monotonic
import numpy as np
import torch

from panel import HERE,OUT,PLAN,MODES,POPULATIONS,load,sha
from wirevm.tools.catalog_model import CatalogModel

SEED = 3101
BATCH = 128


def dataset(split,device):
    info = load(HERE/('social.json' if split=='soda' else split+'.json'))
    fn = OUT/(split+'.npz')
    assert info['protocol']==PLAN and info['sha256']==sha(fn.read_bytes())
    with np.load(fn,allow_pickle=False) as pkg:
        series = pkg['series']
        targets = pkg['targets']
        assert (series[:,:,1]!=0).sum()==info['turns']
        if split!='train':
            assert (targets==-100).all()
        data = [torch.from_numpy(pkg[k]).to(device) for k in ('points','matches','desc','frames')]
    return torch.from_numpy(series).long().to(device),torch.from_numpy(targets).long().to(device),data


def train(mode,series,targets,data,*,destination=OUT):
    device = series.device
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    model = CatalogModel()
    initial = sha(b''.join(p.detach().numpy().tobytes() for p in model.parameters()))
    model.to(device)
    opt = torch.optim.AdamW(model.parameters(),lr=.002)
    losses = []
    start = monotonic()
    for epoch in range(12):
        sums = torch.zeros((),device=device)
        batches = torch.tensor(rng.permutation(len(series)),device=device).split(BATCH)
        for rows in batches:
            opt.zero_grad(set_to_none=True)
            loss = model.loss(*model(series[rows],*data),targets[rows],mode=='anticipation')
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            sums += loss.detach()
        losses.append(round(sums.item()/len(batches),6))
        assert np.isfinite(losses[-1])
        print(mode,epoch+1,losses[-1],round(monotonic()-start,2),flush=True)
    seconds = round(monotonic()-start,2)
    name = destination/(mode+'.npz')
    np.savez_compressed(name,**{k:t.cpu().numpy() for k,t in model.state_dict().items()})
    copy = CatalogModel.load(name)
    assert all(torch.equal(a.cpu(),b) for a,b in zip(model.parameters(),copy.parameters(),strict=True))
    return dict(initial=initial,params=sum(p.numel() for p in model.parameters()),updates=len(batches)*12,
                loss=losses,seconds=seconds,sha256=sha(name.read_bytes()),bytes=name.stat().st_size)


@torch.inference_mode()
def predict(split,nets,device):
    series,_,data = dataset(split,device)
    rows = []
    for batch in series.split(BATCH):
        valid = batch[:,:,1]!=0
        decisions = []
        for net in nets:
            rank,ready = net(batch,*data)
            assert torch.isfinite(rank).all() and torch.isfinite(ready).all()
            ids,now = net.choose(rank,ready)
            decisions.append(torch.stack((ids[valid],now[valid].long()),dim=-1))
        rows.extend(torch.stack(decisions,dim=1).tolist())
    name = OUT/(split+'-moves.json')
    name.write_text(json.dumps(rows,separators=(',',':')))
    print('frozen',split,len(rows),flush=True)
    return sha(name.read_bytes())


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--predict-only',action='store_true')
    cli.add_argument('--device',default='cuda')
    args = cli.parse_args()
    device = torch.device(args.device)
    torch.set_num_threads(1)
    if not args.predict_only:
        tensors = dataset('train',device)
        fits = {m:train(m,*tensors) for m in MODES}
        assert len({v['initial'] for v in fits.values()})==1
        del tensors
        info = dict(protocol=PLAN,seed=SEED,batch=BATCH,device=str(device),torch=str(torch.__version__),
                    training=load(HERE/'train.json')['sha256'],fits=fits)
        (HERE/'fit.json').write_text(json.dumps(info,indent=2)+'\n')
    meta = load(HERE/'fit.json')
    assert meta['protocol']==PLAN
    nets = []
    for m in MODES:
        path = OUT/(m+'.npz')
        assert sha(path.read_bytes())==meta['fits'][m]['sha256']
        nets.append(CatalogModel.load(path).to(device))
    preds = {s:predict(s,nets,device) for s in POPULATIONS}
    (HERE/'moves.json').write_text(json.dumps(preds,indent=2)+'\n')
