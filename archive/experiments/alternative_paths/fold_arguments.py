"""Generate predictions for selector training with the argument scorer's own targets held out."""
import json
from unittest.mock import patch

import numpy as np
import torch

from ceiling import HERE, STORE, PARENT, q
from menus import pack
import learn_changes as prior
from wirevm.tools.revision_model import RevisionModel
from wirevm.tools.operation_changes import padded

DESIGN = q.sha((HERE/'protocol.md').read_bytes())
FIRST = prior.SEEDS[0]


def fold_model(held):
    info = q.load(HERE/'folds.json')
    assert info['protocol']==DESIGN
    path = STORE/str(held)/f'relative-{FIRST}.npz'
    assert q.sha(path.read_bytes())==info['held'][held]['sha256']
    net = RevisionModel(info['width'])
    with np.load(path,allow_pickle=False) as f:
        net.load_state_dict({k:torch.from_numpy(f[k]) for k in f.files})
    return net.eval()


if __name__=='__main__':
    torch.set_num_threads(1)
    meta = q.load(PARENT/'training.json')
    assert meta['plan']==prior.PLAN
    rows = [(uid,j-1) for uid,turns in q.source('train')[1] for j,(_,obs) in enumerate(turns) if obs]
    assert q.sha(json.dumps(rows,separators=(',',':')).encode())==meta['steps']
    fold = np.array([pack.side(uid) for uid,_ in rows])
    data = prior.STORE/'examples.npz'
    assert q.sha(data.read_bytes())==meta['sha256']
    result = dict(protocol=DESIGN,width=meta['width'],boundary=meta['boundary'],source=meta['sha256'],held=[])
    with np.load(data,allow_pickle=False) as f:
        x,y,sizes,roles = [f[k] for k in ('x','y','sizes','roles')]
    for k in (0,1):
        path = STORE/str(k)
        path.mkdir(exist_ok=True)
        role = np.repeat(fold!=k,roles)
        mask = np.repeat(role,sizes)
        source = tuple(torch.from_numpy(a).cuda() for a in (
            np.pad(x[mask],((1,0),(0,0))),np.pad(padded(sizes[role]),((1,0),(0,0))),
            padded(roles[fold!=k]),np.pad(y[role],(1,0),constant_values=-100)))
        with patch.object(prior,'STORE',path):
            stats=prior.learn(source,FIRST,'relative',dict(meta,roles=int(role.sum())))
        stats.update(calls=int((fold!=k).sum()),roles=int(role.sum()),held=k)
        result['held'].append(stats)
    (HERE/'folds.json').write_text(json.dumps(result,indent=2)+'\n')
    for k in (0,1):
        fold_model(k)
