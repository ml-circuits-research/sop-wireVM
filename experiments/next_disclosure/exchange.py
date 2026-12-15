"""Exploratory control against the same choices with their dialogue associations removed."""
from collections import defaultdict
import json
import numpy as np
from acquisition import HERE,load
from score_disclosure import rows_from,HEAD,primary
from score import stats


def compare(split):
    digest = load(HERE/'results.json')['results'][split]['manifest']
    rows = rows_from('next-disclosure-'+split,digest,HEAD)
    groups = defaultdict(list)
    domains = defaultdict(list)
    for r in rows:
        if primary(r):
            domains[r['method']].append(r)
        if r['pair']:
            groups[r['pair']].append(r)
    diffs = {}
    for k,items in sorted(domains.items()):
        delta = 0
        for r in items:
            if r['method']==r['direction']:
                for j,arm in enumerate(('schedule','prefix')):
                    if r[arm]>=0 and (1<<r[arm])&r['new']:
                        delta += 1 if j else -1
        diffs[k] = (len(items),delta)
    observations = []
    for a,b in groups.values():
        if any(r['direction']!=r['method'] or r['prefix']<0 for r in (a,b)):
            continue
        def correct(r,choice):
            return bool((1<<choice)&r['new'])
        original = correct(a,a['prefix']) and correct(b,b['prefix'])
        reversed_ = correct(a,b['prefix']) and correct(b,a['prefix'])
        observations.append((reversed_,original))
    m = len(observations)
    report = stats(np.arange(m),dict(alignment=(np.ones(m,bool),np.array(observations)[:,:,None])),
                   ('swapped','observed'),((1,0),))
    changes = np.array(list(diffs.values()))
    top = int(changes[:,1].argmax())
    report.update(operations=len(changes),gains=int((changes[:,1]>0).sum()),
                  losses=int((changes[:,1]<0).sum()),largest=changes[top].tolist(),
                  remaining=(changes.sum(0)-changes[top]).tolist())
    return report


if __name__=='__main__':
    results = {s:compare(s) for s in ('dev','test')}
    print(results)
    (HERE/'exchange.json').write_text(json.dumps(results,indent=2)+'\n')
