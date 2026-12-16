"""Snapshot bounded address alternatives. The selected operation is predicted on both evaluation splits."""
from pathlib import Path
import os
import json
import sys

import torch
import numpy as np
from candidates import pointer, train_matrices, restore, matrices, tensors, gather, batches, DEVICE
from partition import sha, load, source
from binder import side
from prefixes import SPLITS
from wirevm.tools.discourse import contracts

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['U'])
PLAN = sha((HERE/'protocol.md').read_bytes())
LIMIT = 8


@torch.inference_mode()
def addresses(split):
    train = split=='train'
    if train:
        schema,rows = source(split)
        methods = {c.name:c for c in contracts(schema)}
        items = {(n,j-1):(methods[call[0]],None) for n,turns in rows
                 for j,(_,call) in enumerate(turns) if call}
        assert len(items)==50623
        matrix,tasks = train_matrices(items)
        del items, rows
    else:
        matrix,tasks,_ = matrices(split)
    print(split, 'reading sources', len(tasks),flush=True)
    x = tensors(matrix)
    folds = np.array([side(n) if train else 0 for n,_,_,_ in tasks])
    result = [None]*len(tasks)
    for fold in np.unique(folds):
        model = pointer(int(fold)) if train else restore()
        rows = np.flatnonzero(folds==fold)
        for width,ix in batches(matrix['index'][rows]):
            idx = rows[ix]
            scores = model(*gather(x,torch.as_tensor(idx,device=DEVICE),width))
            prob = torch.log_softmax(scores,dim=1)
            mass,ids = torch.topk(prob[:,1:],LIMIT,dim=1)
            for at,null,weights,addrs in zip(idx,prob[:,0].tolist(),mass.tolist(),ids.tolist(),strict=True):
                n,i,k,mem = tasks[at]
                spans = []
                for weight,address in zip(weights,addrs,strict=True):
                    if weight < -1e8:
                        continue
                    a,b = divmod(address,width)
                    spans.append([weight,*mem.witness(a,b,i)])
                result[at] = (n,i,k,null,spans)
    assert None not in result
    raw = json.dumps(result,separators=(',',':')).encode()
    (OUT/(split+'-sources.json')).write_bytes(raw)
    report = dict(sha256=sha(raw),queries=len(result),addresses=sum(len(r[-1]) for r in result))
    print(split,report,flush=True)
    return report


if __name__=='__main__':
    record = dict(protocol=PLAN,splits={s:addresses(s) for s in SPLITS})
    (HERE/'sources.json').write_text(json.dumps(record,indent=2)+'\n')
