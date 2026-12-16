"""Shared scoring model, with and without an explicit memory of eliciting actions."""
from time import perf_counter
import json
import torch
from torch.nn.functional import cross_entropy

from collect_actions import load, HERE, STORE, PLAN, q
from wirevm.tools.acquisition import Acquisition

SEED = 731
PASSES = 12
BATCH = 256
ARMS = ('without','memory','removed')
SPLITS = ('dev','test','soda')


def fit(name,features,sizes,targets,memory,device):
    data = torch.from_numpy(features).to(device)
    if name=='without':
        data = data.clone()
        data[:,memory:] = 0
    torch.manual_seed(SEED)
    model = Acquisition(data.shape[1]).to(device)
    model.prepare(data)
    update = torch.optim.AdamW(model.parameters(),lr=.002)
    start = perf_counter()
    y = torch.tensor(targets,device=device)
    length = torch.tensor(sizes)
    offset = length.cumsum(0)-length
    losses = []
    # Group similar widths to reduce padding. Each position participates once per pass.
    for epoch in range(PASSES):
        order = torch.randperm(len(length))
        batches = []
        for block in order.split(BATCH*12):
            batches.extend(block[length[block].argsort(stable=True)].split(BATCH))
        total = torch.zeros((),device=device)
        for i in torch.randperm(len(batches)):
            b = batches[i]
            columns = torch.arange(int(length[b].max()))
            valid = columns<length[b,None]
            ix = (offset[b,None]+columns).masked_fill(~valid,0)
            scores,_ = model(data[ix.to(device)],valid.to(device))
            cost = cross_entropy(scores,y[b.to(device)])
            update.zero_grad(set_to_none=True)
            cost.backward()
            update.step()
            total += cost.detach()*len(b)
        losses.append(round(total.item()/len(y),6))
        print(name,epoch+1,losses[-1],round(perf_counter()-start,1),flush=True)
    path = STORE/(name+'.npz')
    model.cpu().eval().save(path)
    restored = Acquisition.load(path)
    assert all(torch.equal(a,b) for a,b in zip(model.state_dict().values(),restored.state_dict().values(),strict=True))
    return dict(losses=losses,bytes=path.stat().st_size,parameters=sum(p.numel() for p in model.parameters()),
                sha256=q.sha(path.read_bytes()))


def models():
    fit = q.load(HERE/'fit.json')
    assert fit['protocol']==PLAN
    for name in ARMS[:2]:
        file = STORE/(name+'.npz')
        assert fit[name]['sha256']==q.sha(file.read_bytes())
        yield Acquisition.load(file)


if __name__=='__main__':
    torch.set_num_threads(2)
    for split in SPLITS[:2]:
        probe = q.load(HERE/(split+'.json'))
        assert probe['protocol']==PLAN and probe['counts']['multiple']>0
    x,groups,memory = load('train')
    sizes,targets = zip(*[(row[0],row[1]) for *_,steps in groups for row in steps])
    assert sum(sizes)==len(x)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    report = dict(protocol=PLAN,seed=SEED,passes=PASSES,batch=BATCH,history_start=memory,
                  device=torch.cuda.get_device_name(0) if device=='cuda' else device,
                  positions=len(sizes),stop=targets.count(0),train=q.sha((HERE/'train.json').read_bytes()))
    for name in ARMS[:2]:
        report[name] = fit(name,x,sizes,targets,memory,device)
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
