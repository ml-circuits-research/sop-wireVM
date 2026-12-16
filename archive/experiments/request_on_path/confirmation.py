"""Retrospective use of CONFIRM annotations, never available to either selector."""
from collections import Counter
from itertools import groupby
import json

from earned import files, HERE, OUT, sha


def check(split):
    raw = (OUT/(split+'.json')).read_bytes()
    assert sha(raw)==json.loads((HERE/'frozen.json').read_bytes())[split]
    rows = json.loads(raw)
    reached = {(r['dialogue'],r['turn']):r for r in rows if r['transaction']}
    history = Counter()
    for _,steps in groupby(rows,key=lambda r:r['dialogue']):
        series = list(steps)
        history['completed_with_transaction']+=int(series[-1]['match'] and any(r['transaction'] for r in series))
    for _,name,dialogs in files((split,)):
        if name=='schema.json':
            continue
        for d in dialogs:
            for i,t in enumerate(d['turns']):
                r = reached.pop((d['dialogue_id'],i),None)
                if not r:
                    continue
                previous = d['turns'][i-1]['frames'] if i else []
                marked = any(a['act']=='CONFIRM' for f in previous for a in f['actions'])
                label = 'correct' if r['match'] else 'wrong_due' if r['due'] else 'premature'
                history[label]+=1
                history[label+'_following_confirmation']+=int(marked)
    assert not reached
    return dict(history)


if __name__=='__main__':
    info = {s:check(s) for s in ('dev','test')}
    print(info)
    (HERE/'confirmation.json').write_text(json.dumps(info,indent=2)+'\n')
