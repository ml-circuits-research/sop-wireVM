"""Recreate both parent models without seeing any dialogue in the scoring fold."""
import json
import os
from pathlib import Path
import numpy as np
import torch

import learn_catalog as dest
import fit_disclosure as ask
from acquisition import ENTRY,MODES,corpus,sha,load,Catalog,HERE as PRIOR,observations
from binder import side

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['GATEDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())


def folds(schema,ds):
    lib = Catalog(schema)
    keys,labels,methods = [],[],[]
    for n,turns in ds:
        when,call = next((i-1,c) for i,(_,c) in enumerate(turns) if c)
        fields = lib.methods[lib.indices[call[0]]].required
        if not fields or not set(fields)<=call[1].keys():
            continue
        for i in range(0,when,2):
            keys.append((n,i))
            labels.append(observations(turns,i,fields,call[1]))
            methods.append(lib.indices[call[0]])
    assert sha(json.dumps(keys).encode())==load(PRIOR/'train.json')['panel']
    return keys,labels,methods


if __name__=='__main__':
    torch.set_num_threads(1)
    device = torch.device(ask.DEVICE)
    schema,ds = corpus('train')
    keys,labels,methods = folds(schema,ds)
    a = np.array([side(n) for n,_ in ds])
    b = np.array([side(n) for n,_ in keys])
    x = ask.dataset('train')
    y = x['labels'].cpu().numpy()
    assert all(np.array_equal(y[i,:len(ys)],ys) for i,ys in enumerate(labels))
    order = [(n,i) for n,turns in ds for i in range(0,len(turns),2)]
    assert sha(json.dumps(order).encode())==load(ENTRY/'train.json')['keys']
    series,targets,data = dest.dataset('train',device)
    info = dict(protocol=PLAN,folds=[])
    for f in (0,1):
        path = OUT/str(f)
        path.mkdir(exist_ok=True)
        idx = torch.as_tensor(np.flatnonzero(a!=f),device=device)
        net = dest.train('anticipation',series[idx],targets[idx],data,destination=path)
        rows = torch.as_tensor(np.flatnonzero(b!=f),device=device)
        subset = {k:v if k in ('meta','desc') else v[rows] for k,v in x.items()}
        _,ranker = ask.train(subset,'prefix',destination=path)
        info['folds'].append(dict(held=f,dialogs=int((a!=f).sum()),roles=len(rows),
                            destination=net,disclosure=ranker))
    (HERE/'parents.json').write_text(json.dumps(info,indent=2)+'\n')
