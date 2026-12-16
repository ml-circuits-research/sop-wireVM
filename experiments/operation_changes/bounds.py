"""How many whole paths can change if method and timing are held fixed?"""
from collections import Counter
import json
import os
from pathlib import Path
from ledger import prepared
from menus import HERE as PARENT, q

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['Z'])


def upper(split,view):
    turns = dict(q.source(split)[1])
    records,_,indices,_,_ = prepared(split,view,q.load(PARENT/'frozen.json'))
    stats = {'combined':Counter(),'read':Counter()}
    t = 0
    for uid,series in records:
        for k,counts in enumerate(stats.values()):
            exact = method = True
            previous = False
            first_error = None
            differences = 0
            for j,(_,menu) in enumerate(series):
                obs = turns[uid][2*j+1][1]
                idx = indices[t+j,0,k]
                if idx<2 or not obs or tuple(menu[idx-2][0])!=obs[0]:
                    if idx>=2 or obs:
                        method = exact = False
                        if first_error is None:
                            first_error = 'missing' if idx<2 else 'early' if not obs else 'other_method'
                        break
                    continue
                if obs[1]!=menu[idx-2][1]:
                    differences+=1
                    exact = False
                    if first_error is None:
                        first_error = 'later_args' if previous else 'initial_args'
                previous = True
            counts['paths']+=1
            counts['exact']+=int(exact)
            counts['method']+=int(method)
            if first_error:
                counts[first_error]+=1
                if method:
                    counts['can_fix_'+first_error]+=1
                    counts['changes_'+str(differences)]+=1
        t+=len(series)
    assert t==len(indices)
    ref = q.load(PARENT/'results.json')[split]
    for k,policy in zip(('combined','read'),('all','read')):
        assert stats[k]['exact']==ref[policy]['raw']['hidden' if view=='hidden' else 'complete'][0]
    return stats


if __name__=='__main__':
    out = {s:{v:upper(s,v) for v in ('hidden','visible')} for s in ('dev','test')}
    (HERE/'bounds.json').write_text(json.dumps(out,indent=2)+'\n')
    for s,rows in out.items():
        print(s,rows['hidden'])
