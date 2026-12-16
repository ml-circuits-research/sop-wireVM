"""Fixed-volume comparison on archived prefixes and a position-only prior."""
from collections import defaultdict
import argparse
import json

import numpy as np

from assess import MODES, GROUPS, contrast
from ledger import prepared, rows_from, publish, HEADER, SCALE
from menus import HERE, q, pack
from freeze_actions import NAMES
from fit import OBS

COLUMNS = ('dialogue','turn','position_loss')+tuple('choice_'+a for a in NAMES)


def positions(seq):
    entered = elapsed = 0
    for target in seq:
        yield (entered,elapsed),min(target,2)
        if target:
            entered = 1
            elapsed = 0
        else:
            elapsed+=1


def prior():
    counts = defaultdict(lambda:np.ones(3,int))
    path = OBS/'targets.json'
    spec = q.load(HERE/'fit.json')['source']
    assert q.sha(path.read_bytes())==spec['labels']
    for uid,series in q.load(path):
        for k,y in positions(series):
            counts[k][y]+=1
    def losses(v):
        return np.rint(-SCALE*np.log(v/np.sum(v))).astype(int)
    return {k:losses(v) for k,v in counts.items()},losses(np.asarray(spec['counts']))


def panel(split,ref):
    book = q.load(HERE/'frozen.json')
    groups,_,decisions,_,logp = prepared(split,'hidden',book)
    original = dict(q.source(split)[1])
    costs,base = prior()
    labels,tx,position = [],[],[]
    for uid,steps in groups:
        y = [pack.label(menu,original[uid][2*j+1][1]) for j,(_,menu) in enumerate(steps)]
        position.extend(costs.get(k,base)[t] for k,t in positions(y))
        labels.extend(y)
        for _,menu in steps:
            tx.append([True,True]+[bool(a[3]) for a in menu]+[True]*(logp.shape[-1]-2-len(menu)))
    labels = np.array(labels)
    assert np.array_equal(labels.clip(max=2),[r['availability'] for r in ref])
    k = int((decisions[:,0,1]>0).sum())
    assert k==sum(r['previous_hidden']>=5 for r in ref)
    values = np.where(np.array(tx)[:,None,:],-np.inf,logp)
    top = values.max(-1)
    chosen = values.argmax(-1)
    budget = np.argsort(-top,axis=0,kind='stable')[:k]
    assert np.isfinite(np.take_along_axis(top,budget,axis=0)).all()
    codes = np.zeros_like(chosen)
    np.put_along_axis(codes,budget,1,axis=0)
    codes *= 1+(chosen==labels[:,None])
    for record,p,row in zip(ref,position,codes,strict=True):
        yield record['dialogue'],record['turn'],p,*row


def summarize(rows,ref):
    assert [(r['dialogue'],r['turn']) for r in ref]==[r[:2] for r in rows]
    starts = np.flatnonzero([r['turn']==0 for r in ref])
    codes = np.array([r[3:] for r in rows])
    k = sum(r['previous_hidden']>=5 for r in ref)
    assert ((codes>0).sum(0)==k).all()
    exact = np.add.reduceat((codes==2).astype(int),starts,axis=0)
    idle = np.array([not r['due'] for r in ref])
    tx = np.array([r['transaction'] for r in ref],bool)
    results = dict(exact=exact.sum(0),no_call_due=(codes[idle]>0).sum(0),transaction_due=(codes[tx]>0).sum(0))
    change = {}
    for j,i in [(1,0),(2,0),(3,0),(2,1),(3,2)]:
        change[MODES[j]+'_vs_'+MODES[i]]=contrast(exact[:,GROUPS[j]].mean(1)-exact[:,GROUPS[i]].mean(1))
    return dict(budget=k,position_loss=round(float(np.mean([r[2] for r in rows]))/SCALE,6),
                raw={k:v.tolist() for k,v in results.items()},
                mean={k:[round(float(v[g].mean()),4) for g in GROUPS] for k,v in results.items()},
                change=change)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    report = dict(design=q.sha((HERE/'equal.md').read_bytes()),parent=q.sha((HERE/'results.json').read_bytes()),
                  columns=NAMES,groups=MODES)
    path = HERE/'equal.json'
    for split in ('dev','test'):
        digest = q.load(HERE/'results.json')[split]['manifest']
        ref = rows_from('earned-operations-'+split,digest,HEADER)
        tag = 'operation-volume-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
        else:
            rows = list(panel(split,ref))
            summarize(rows,ref)
            digest = publish('toolVSS/'+tag+'-v1',COLUMNS,rows)
        records = rows_from(tag,digest,COLUMNS)
        result = summarize([tuple(r[k] for k in COLUMNS) for r in records],ref)
        report[split] = dict(result,manifest=digest)
        print(split,result['budget'],result['position_loss'],result['mean'],result['change'],flush=True)
    if args.verify:
        assert q.load(path)==json.loads(json.dumps(report))
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
