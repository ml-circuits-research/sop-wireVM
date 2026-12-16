"""Cross-fit forecasters of the destination and information still to be requested."""
import json

import numpy as np
import torch
from torch.nn import functional as F

from forecast_inputs import PLAN, TRAIN, HERE, STORE, c, q, rows
from fit_actions import PASSES, BATCH, SEED, models as parents
from wirevm.tools.acquisition import Acquisition
from wirevm.tools.remaining_questions import coordinates

BOOK = HERE/'fit.json'
ARMS = ('prior','immediate','remaining','replaced')
TARGETS = ('destination','now','later')


def segments(indices,lengths):
    blocks = []
    for block in indices.split(BATCH*12):
        blocks.extend(block[lengths[block].argsort(stable=True)].split(BATCH))
    return blocks


def padded(b,length,offset):
    col = torch.arange(int(length[b].max()))
    mask = col<length[b,None]
    return (offset[b,None]+col).masked_fill(~mask,0),mask


def fit(data,sizes,labels,device,*,binary=False,training=None,other=None):
    length = torch.as_tensor(sizes,dtype=torch.long)
    offset = length.cumsum(0)-length
    assert int(length.sum())==len(data)
    x = torch.as_tensor(data,device=device)
    y = torch.as_tensor(labels,device=device)
    eligible = torch.where(length>0)[0] if training is None else torch.where(training & (length>0))[0]
    torch.manual_seed(SEED)
    model = Acquisition(x.shape[1]).to(device)
    if training is None:
        model.prepare(x)
    else:
        model.prepare(x[training.repeat_interleave(length).to(device)])
    opt = torch.optim.AdamW(model.parameters(),lr=.002)
    losses = []
    for epoch in range(PASSES):
        total = 0.
        batches = segments(eligible[torch.randperm(len(eligible))],length)
        for i in torch.randperm(len(batches)):
            b = batches[i]
            ix, valid = padded(b,length,offset)
            ix,valid = ix.to(device),valid.to(device)
            scores,_ = model(x[ix],valid)
            if binary:
                costs = F.binary_cross_entropy_with_logits(scores.masked_fill(~valid,0),y[ix],reduction='none')
                loss = ((costs*valid).sum(1)/valid.sum(1)).mean()
            else:
                loss = F.cross_entropy(scores,y[b.to(device)])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            total += float(loss.detach())*len(b)
        losses.append(round(total/len(eligible),6))
    model.eval()
    if other is not None:
        assert training is not None
        test = torch.where(~training & (length>0))[0]
        assert not torch.isin(test,eligible).any()
        with torch.inference_mode():
            for b in segments(test,length):
                ix,valid = padded(b,length,offset)
                scores,_ = model(x[ix.to(device)],valid.to(device))
                values = scores.sigmoid() if binary else scores.softmax(-1)
                assert np.isnan(other[ix[valid].numpy()]).all()
                other[ix[valid].numpy()] = values.cpu()[valid].numpy()
    return model.cpu(),dict(positions=len(eligible),losses=losses,parameters=sum(p.numel() for p in model.parameters()))


def save(name,model,stats):
    path = STORE/(name+'.npz')
    model.save(path)
    restored = Acquisition.load(path)
    assert all(torch.equal(t,restored.state_dict()[k]) for k,t in model.state_dict().items())
    return dict(stats,size=path.stat().st_size,sha256=q.sha(path.read_bytes()))


def restore():
    book = q.load(BOOK)
    assert book['design']==PLAN and book['input']==q.sha(TRAIN.read_bytes())
    def read(k):
        path = STORE/(k+'.npz')
        assert q.sha(path.read_bytes())==book[k]['sha256']
        return Acquisition.load(path)
    _,prior = parents()
    predictors = tuple(read(k) for k in TARGETS)
    early,late = read(ARMS[1]),read(ARMS[2])
    return predictors,(prior,early,late,late)


def train():
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    report = dict(design=PLAN,input=q.sha(TRAIN.read_bytes()),seed=SEED,passes=PASSES,batch=BATCH,
                  device=torch.cuda.get_device_name(0) if device=='cuda' else device)
    table = rows()
    graph = STORE/'graph.npz'
    assert q.sha(graph.read_bytes())==q.load(TRAIN)['sha256']
    x,_,_ = c.load('train')
    with np.load(graph,allow_pickle=False) as file:
        method = file['method']
        singles = x[file['single']]
        edges = np.unpackbits(file['edge'],axis=1,count=method.shape[1]-1).astype(bool)
        asks = np.unpackbits(file['field'],axis=1).astype(bool)
    fold = torch.tensor([r['fold'] for r in table])
    forecasts = {}
    for name in TARGETS:
        binary = name!='destination'
        if binary:
            sizes = [r['fields'] for r in table]
            feature = singles
            labels = np.asarray([(r[name]>>j)&1 for r in table for j in range(r['fields'])],np.float32)
        else:
            sizes = [r['methods']+1 for r in table]
            feature = method.reshape(-1,method.shape[-1])
            labels = [r[name] for r in table]
        out = forecasts[name] = np.full(len(feature),np.nan,np.float32)
        split = []
        for half in (0,1):
            _,stats = fit(feature,sizes,labels,device,binary=binary,training=fold!=half,other=out)
            split.append(stats)
            print(name,half,stats['losses'][-1],flush=True)
        assert np.isfinite(out).all()
        model,stats = fit(feature,sizes,labels,device,binary=binary)
        report[name] = save(name,model,dict(stats,folds=split,held=q.sha(out.tobytes())))
        print(name,'full',stats['losses'][-1],flush=True)
    targets = [r['next_action'] for r in table]
    sizes = [r['actions'] for r in table]
    for name,which in zip(ARMS[1:3],TARGETS[1:],strict=True):
        added = []
        a = b = d = 0
        for r in table:
            n,f,m = r['actions'],r['fields'],r['methods']+1
            added.append(coordinates(edges[a:a+n],asks[a:a+n,:f],forecasts['destination'][d:d+m],
                                     forecasts[which][b:b+f]))
            a,b,d = a+n,b+f,d+m
        assert (a,b,d)==(len(x),len(singles),len(forecasts['destination']))
        full = np.column_stack((x,np.concatenate(added)))
        model,stats = fit(full,sizes,targets,device)
        report[name] = save(name,model,stats)
        print(name,stats['losses'][-1],flush=True)
        del full
    BOOK.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    torch.set_num_threads(1)
    train()
