"""Freeze both alternative decisions at the first conditional menu of every dialogue."""
from dataclasses import asdict,astuple
import json
from multiprocessing import get_context
import torch
from fit_effects import HERE,DATA,NAMES,PLAN,models,at,q


def project(item):
    uid,n,t,expected = item
    method,menu,views = at(q.ds[n],t,q.syntax,q.policy,q.offers)
    assert json.loads(json.dumps(asdict(menu)))==expected
    group = (method,menu.role,menu.options[0].source=='public')
    predictions = [m.effects(views) for m in weights]
    return uid,t,group,[astuple(v) for v in predictions]


if __name__=='__main__':
    torch.set_num_threads(1)
    weights = models()
    frozen = q.load(q.HERE/'frozen.json')
    assert frozen['protocol']==q.PLAN
    summary = dict(protocol=PLAN,models=NAMES,fit=q.sha((HERE/'fit.json').read_bytes()))
    for split in q.SPLITS:
        q.setup(split)
        blob = (q.DATA/(split+'.json')).read_bytes()
        assert q.sha(blob)==frozen[split]['sha256']
        jobs = []
        for j,(n,steps) in enumerate(json.loads(blob)):
            for t,role,menu in steps:
                if menu:
                    jobs.append((str(j) if split=='soda' else n,n,t,menu))
                    break
        with get_context('fork').Pool(12) as pool:
            out = pool.map(project,jobs,chunksize=8)
        groups = {g:i for i,g in enumerate(sorted({g for _,_,g,_ in out}))}
        records = [[n,t,groups[g],int(g[-1]),pred] for n,t,g,pred in out]
        payload = json.dumps(records,separators=(',',':')).encode()
        (DATA/(split+'.json')).write_bytes(payload)
        summary[split] = dict(parent=q.sha(blob),sha256=q.sha(payload),conditional=len(out),groups=len(groups))
        print(split,summary[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(summary,indent=2)+'\n')
