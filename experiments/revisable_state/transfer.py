"""Exploratory check after the main paired result. Keep the same frozen predictions."""
from collections import defaultdict
import json

import numpy as np
from evidence import PLAN, HERE, OUT, load, sha, source, SPLITS
from prefixes import timeline
from evaluate import HEAD, rows_from, stats, ARMS, PAIRS


def transfer(split):
    metadata = load(HERE/'results.json')
    assert metadata['protocol']==PLAN
    rows = rows_from('revisable-state-'+split,metadata['results'][split]['manifest'],HEAD)
    keys = [(n,i,old[0]) for n,ts in source(split)[1] for i,_,_,old in timeline(ts) if old]
    movement = load(OUT/(split+'.json'))
    assert sha((OUT/(split+'.json')).read_bytes())==load(HERE/'frozen.json')['held'][split]['sha256']
    by_key = {(n,i):s for n,i,s in keys}
    assert all(by_key[tuple(entry['key'])]==entry['method'][0] for entry in movement)
    assert [(r['dialogue'],r['turn']) for r in rows]==list(by_key)
    services = np.array([s for n,i,s in keys])
    domains = np.array([s.rsplit('_',1)[0] for s in services])
    local = np.array([r['goal']>=2 for r in rows])
    names = np.array([r['dialogue'] for r in rows])
    matrix = lambda key:np.array([[r[a+'_'+key] for a in ARMS] for r in rows])
    good = matrix('exact')
    wrong = matrix('full')-good
    net = good-wrong
    def aggregate(segment):
        use = local & segment
        return dict(local=int(use.sum()),exact=good[use].sum(0).tolist(),
                    wrong=wrong[segment].sum(0).tolist(),net=net[segment].sum(0).tolist())
    table = {k:aggregate(domains==k) for k in sorted(set(domains))}
    strongest = max(table,key=lambda k:table[k]['exact'][2]-table[k]['exact'][1])
    keep = domains!=strongest
    stats_ = stats(names,dict(exact_others=(local&keep,good[:,:,None]),net_others=(keep,net[:,:,None])),
                   ARMS,PAIRS)
    print(split, strongest, stats_)
    for k,v in table.items():
        print(k,v['local'],v['exact'],v['net'])
    return dict(domains=table,omitted=strongest,remaining=stats_)


if __name__=='__main__':
    report = {s:transfer(s) for s in SPLITS[1:]}
    (HERE/'transfer.json').write_text(json.dumps(report,indent=2)+'\n')
