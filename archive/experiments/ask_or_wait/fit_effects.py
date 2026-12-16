"""Fit two decisions from the same paired counterfactuals. No held dialogue is loaded."""
from dataclasses import astuple
import json
from multiprocessing import get_context
import numpy as np
import torch

import training_paths as tp
from training_paths import q,DATA,HERE,PLAN,side
from wirevm.tools.ask_or_wait import profile,Readout

NAMES = ('schedule','history')
LABELS = ('productive','gain','loss','harm')


def at(turns,turn,syntax,policy,offers):
    assert 0<=turn<len(turns) and turn%2==0
    prefix = [(t,syntax[t],obs) for t,obs in turns[:turn+1]]
    assert prefix[-1][2] is None
    d = policy.propose(prefix)
    menu = offers.build(prefix,d)
    assert menu
    return d.projection.contract.name,menu,profile(policy,prefix,d,menu)


def project(item):
    n,r = item
    method,menu,views = at(tp.ds[n],r['turn'],tp.syntax,tp.policies[side(n)],tp.offers)
    assert list(method)==r['method'] and menu.role==r['role'] and len(menu.options)==r['size']
    assert (menu.options[0].source=='public')==r['public']
    return views


def models():
    report = q.load(HERE/'fit.json')
    assert report['protocol']==PLAN
    out = []
    for name in NAMES:
        path = DATA/(name+'.npz')
        assert q.sha(path.read_bytes())==report[name]['sha256']
        out.append(Readout.load(path))
    return out


if __name__=='__main__':
    torch.set_num_threads(1)
    meta = q.load(HERE/'train.json')
    blob = (DATA/'pairs.json').read_bytes()
    assert meta['sha256']==q.sha(blob)
    for k,v in tp.setup().items():
        assert meta[k]==v
    rows = json.loads(blob)
    with get_context('fork').Pool(12) as pool:
        views = pool.map(project,rows,chunksize=8)
    y = np.array([[r[k] for k in LABELS] for _,r in rows])
    report = dict(protocol=PLAN,labels=LABELS,rows=len(rows),parent=meta['sha256'])
    for name,x in zip(NAMES,(np.stack([a for a,b in views]),np.stack([np.concatenate(v) for v in views]))):
        model = Readout.fit(x,y)
        path = DATA/(name+'.npz')
        model.save(path)
        check = Readout.load(path)
        np.testing.assert_allclose([astuple(check.effects(v)) for v in views],model.predict(x),atol=1e-12)
        report[name] = dict(features=x.shape[1],bytes=path.stat().st_size,sha256=q.sha(path.read_bytes()))
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
