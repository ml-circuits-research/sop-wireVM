"""Transfer the previous activity level using held dialogue folds on training only."""
import json
import numpy as np
import torch

from menus import HERE,STORE,q,pack
from fit import SEEDS,OBS,training,fit,Dataset,BATCH,OperationForecast
from freeze_actions import predict,models

PLAN = q.sha((HERE/'online.md').read_bytes())


@torch.no_grad()
def highest(model,data):
    values = []
    for batch in torch.arange(len(data.step)).split(BATCH):
        p,x,mask = data.inputs(batch)
        scores = model.step(p,x,mask)[0]
        tx = x[...,4].bool()
        prob = scores.softmax(-1)[...,2:].masked_fill(tx,0)
        best = prob.amax(-1)
        values.append(best.masked_fill((prob==best.unsqueeze(-1)).sum(-1)>1,0)[mask.any(-1)].cpu())
    return torch.cat(values)


def subset(data,ids):
    return Dataset(data.points,data.step[ids],data.features[ids],data.mask[ids],data.labels[ids])


if __name__=='__main__':
    torch.set_num_threads(2)
    device = torch.device('cuda')
    _,data,meta = training('cpu')
    original = models()['previous']
    actions,_,_ = predict(data,original)
    k = int((actions[:,1]>=2).sum())
    rows = q.load(OBS/'targets.json')
    halves = np.array([pack.side(uid) for uid,_ in rows])
    assert len(rows)==len(data.labels) and (data.labels>=0).sum()==meta['turns']
    info = dict(protocol=PLAN,training=meta,volume=k,folds=[],cutoffs={})
    estimates = {s:[] for s in SEEDS}
    data.points = data.points.to(device)
    for j in (0,1):
        work = STORE/f'fold-{j}'
        work.mkdir(exist_ok=True)
        ids,other = [torch.from_numpy(np.flatnonzero(halves==h)) for h in (1-j,j)]
        assert set(ids.tolist()).isdisjoint(other.tolist())
        X,Y = subset(data,ids),subset(data,other)
        raw = X.features[X.mask]
        for panel in (X,Y):
            panel.features = panel.features.to(device)
            panel.mask = panel.mask.to(device)
            panel.step = panel.step.to(device)
            panel.labels = panel.labels.to(device)
        fold = dict(held=j,training=len(ids),held_dialogues=len(other),fits={})
        for s in SEEDS:
            result = fit(raw,X,'current',s,device,destination=work)
            scores = highest(OperationForecast.load(work/result['file']).to(device),Y)
            estimates[s].append(scores)
            fold['fits'][s]=result
        info['folds'].append(fold)
    for seed,parts in estimates.items():
        x = torch.cat(parts).double().sort(descending=True).values
        assert len(x)==meta['turns'] and x[k-1]>0
        threshold = float((x[k-1]+x[k])/2)
        info['cutoffs'][seed]=dict(value=threshold,selected=int((x>threshold).sum()),
                                   lower=float(x[k]),upper=float(x[k-1]))
    print(k,info['cutoffs'],flush=True)
    (HERE/'calibration.json').write_text(json.dumps(info,indent=2)+'\n')
