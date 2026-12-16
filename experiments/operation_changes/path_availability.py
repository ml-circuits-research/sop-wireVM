"""Post-hoc attribution on the released ledgers. No change to any trained model or rule."""
import json

import numpy as np
from score_changes import HERE, q, HEADER, ORDER, GROUPS, rows_from


def explain(split, info):
    data = rows_from('operation-changes-'+split,info[split]['manifest'],HEADER)
    uid = np.array([r['dialogue'] for r in data])
    starts = np.r_[0,1+np.flatnonzero(uid[1:]!=uid[:-1])]
    due = np.array([r['due'] for r in data],bool)[:,None]
    tx = np.array([r['transaction'] for r in data],bool)[:,None]
    def matrix(key):
        return np.array([[r[n+'_'+key] for n in ORDER] for r in data])
    def every(x):
        return np.logical_and.reduceat(x,starts)
    def stats(**parts):
        return {k:[round(float(a[:,g].sum(0).mean()),4) for g in GROUPS] for k,a in parts.items()}
    offered = matrix('offered').astype(bool)
    hidden = matrix('hidden')
    result = {}
    for policy in ['read','all']:
        codes = np.where(hidden>=5,hidden-5,0) if policy=='read' else hidden%5
        exact = every(np.where(due, (codes==2)|(codes==4), codes==0))
        possible = every((~due|offered)&(~tx if policy=='read' else True))
        assert not np.any(exact&~possible)
        assert np.array_equal(exact.sum(0),info[split][policy]['raw']['hidden'])
        base = possible[:,:1]
        previous = exact[:,:1]
        gain = exact & ~previous
        loss = previous & ~exact
        result[policy] = stats(possible=possible,possible_both=possible&base,exact=exact,
                               gained_newly_possible=gain&~base,gained_already_possible=gain&base,
                               lost_now_impossible=loss&~possible,lost_still_possible=loss&possible)
    return result


if __name__=='__main__':
    info = q.load(HERE/'results.json')
    results = {s:explain(s,info) for s in ('dev','test')}
    (HERE/'path-availability.json').write_text(json.dumps(results,indent=2)+'\n')
    for split,policies in results.items():
        for policy,changes in policies.items():
            print(split,policy,changes)
