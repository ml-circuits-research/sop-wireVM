"""Compare a single demonstration and resampling complete, executable alternatives."""
from itertools import groupby
import json

import numpy as np
import torch
from torch.nn.functional import cross_entropy

from paths import load,c,q,HERE,STORE,PLAN,TRAIN,EXTRA
from fit_actions import PASSES,SEED,BATCH,models
from wirevm.tools.acquisition import Acquisition

FIT = HERE/'fit.json'
WEIGHT = STORE/'routes.npz'


def schedule(table,base_size,groups):
    dialogues = []
    for (uid,it),old in zip(groupby(table,key=lambda r:r['dialogue']),groups,strict=True):
        assert uid==old[0]
        choices = []
        for j,moves in groupby(it,key=lambda r:r['route']):
            choices.append([(r['offset']+(base_size if j else 0),r['actions'],r['choice']) for r in moves])
        assert [x[1:] for x in choices[0]]==[tuple(t[:2]) for t in old[-1]]
        dialogues.append(choices)
    rng = np.random.default_rng(SEED)
    for _ in range(PASSES):
        selected = []
        replaced = 0
        for choices in dialogues:
            n = len(choices[0])
            pick = int(rng.integers(len(choices))) if len(choices)>1 else 0
            if pick==0:
                selected.extend(choices[0])
                continue
            replaced += 1
            route = choices[pick]
            cycles,extra = divmod(n,len(route))
            selected.extend(route*cycles)
            if extra:
                selected.extend(route[i] for i in rng.permutation(len(route))[:extra])
        yield np.asarray(selected,np.int64),replaced


def inputs():
    table = load()
    meta = q.load(TRAIN)
    assert meta['augmented']>0 and q.sha(EXTRA.read_bytes())==meta['sha256']
    base,groups,memory = c.load('train')
    alt = np.memmap(EXTRA,dtype=base.dtype,mode='r',shape=(meta['rows'],base.shape[1]))
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    data = torch.from_numpy(np.concatenate((base,alt))).to(device)
    _,ref = models()
    return data, ref, table, base.shape, groups, memory, meta, device


def fit(inputs,seed,augment):
    data,ref,table,shape,groups,memory,meta,device = inputs
    torch.manual_seed(seed)
    model = Acquisition(shape[1]).to(device)
    model.center.copy_(ref.center)
    model.scale.copy_(ref.scale)
    optimizer = torch.optim.AdamW(model.parameters(),lr=.002)
    epochs = []
    fixed = np.array([(r['offset'],r['actions'],r['choice']) for r in table if not r['route']],np.int64)
    epochs_data = schedule(table,shape[0],groups) if augment else [(fixed,0)]*PASSES
    for selected,changed in epochs_data:
        assert len(selected)==meta['original']
        offset,length,y = torch.from_numpy(selected.T.copy())
        y = y.to(device)
        batches = []
        for block in torch.randperm(len(length)).split(BATCH*12):
            batches.extend(block[length[block].argsort(stable=True)].split(BATCH))
        total = 0.
        for ix in torch.randperm(len(batches)):
            b = batches[ix]
            col = torch.arange(int(length[b].max()))
            valid = col<length[b,None]
            indices = (offset[b,None]+col).masked_fill(~valid,0)
            scores,_ = model(data[indices.to(device)],valid.to(device))
            cost = cross_entropy(scores,y[b.to(device)])
            optimizer.zero_grad(set_to_none=True)
            cost.backward()
            optimizer.step()
            total += cost.detach()*len(b)
        epochs.append(dict(schedule=q.sha(selected.tobytes()),positions=len(selected),updates=len(batches),
                           replaced=changed,loss=round(total.item()/len(selected),6)))
        print(len(epochs),changed,epochs[-1]['loss'],flush=True)
    return model.cpu().eval(), epochs


def train():
    bundle = inputs()
    model,epochs = fit(bundle,SEED,True)
    memory,device = bundle[5],bundle[-1]
    model.save(WEIGHT)
    copy = Acquisition.load(WEIGHT)
    assert all(torch.equal(t,copy.state_dict()[k]) for k,t in model.state_dict().items())
    record = dict(protocol=PLAN,training=q.sha(TRAIN.read_bytes()),control=q.sha((c.HERE/'fit.json').read_bytes()),
                  seed=SEED,batch=BATCH,passes=PASSES,epochs=epochs,history_start=memory,
                  device=torch.cuda.get_device_name(0) if device=='cuda' else device,
                  parameters=sum(p.numel() for p in model.parameters()),size=WEIGHT.stat().st_size,
                  sha256=q.sha(WEIGHT.read_bytes()))
    FIT.write_text(json.dumps(record,indent=2)+'\n')


def policies():
    report = q.load(FIT)
    assert report['protocol']==PLAN and report['training']==q.sha(TRAIN.read_bytes())
    assert report['control']==q.sha((c.HERE/'fit.json').read_bytes())
    assert q.sha(WEIGHT.read_bytes())==report['sha256']
    _,ref = models()
    return ref,Acquisition.load(WEIGHT)


if __name__=='__main__':
    torch.set_num_threads(2)
    train()
