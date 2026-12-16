"""Measure the maximum possible coverage on previous, already published menus."""
from itertools import groupby
from collections import Counter
from pathlib import Path
import json
import os

from score_changes import HEADER, HERE as PARENT, q, rows_from
from learn_changes import SEEDS

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['U'])


def paths(split):
    info = q.load(PARENT/'results.json')
    records = rows_from('operation-changes-'+split,info[split]['manifest'],HEADER)
    result = {}
    for seed in SEEDS:
        sums = {'all':Counter(),'read':Counter()}
        for _,rows in groupby(records,lambda r:r['dialogue']):
            calls = [r for r in rows if r['due']]
            earlier = [r['previous_offered'] for r in calls]
            revised = [r[f'relative_{seed}_offered'] for r in calls]
            both = all(a or b for a,b in zip(earlier,revised,strict=True))
            for kind,c in sums.items():
                if kind=='read' and any(r['transaction'] for r in calls):
                    continue
                c['eligible']+=1
                c['previous']+=int(all(earlier))
                c['relative']+=int(all(revised))
                c['either']+=int(both)
                c['need_switch']+=int(both and not all(earlier) and not all(revised))
                c['need_old']+=int(both and not all(revised))
                c['need_new']+=int(both and not all(earlier))
                c['multiple']+=int(both and len(calls)>1)
        result[seed]=sums
    return result


if __name__=='__main__':
    out = {s:paths(s) for s in ('dev','test')}
    (HERE/'ceiling.json').write_text(json.dumps(out,indent=2)+'\n')
    for s,raw in out.items():
        for k in ('read','all'):
            print(s,k,{x:round(sum(c[k][x] for c in raw.values())/len(SEEDS),2) for x in raw[SEEDS[0]][k]})
