"""Allocate demonstrations once, keeping query duplicates out of the comparison."""
from collections import defaultdict, Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import pickle

from episodes import record, WORK
from outcome import execute
from wirevm.tools.dialogue_space import pieces

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['EXAMPLES'])


def sha(text):
    return sha256(text.encode()).hexdigest()


def opening(e):
    return tuple(pieces(e.turns[0][1]))


def intent(e):
    return e.name,tuple(sorted(e.parameters.items()))


def fold(uid):
    return int(sha('fold'+uid),16)%4


def bank(pool,tables,excluded=()):
    reserved=defaultdict(list)
    seen={opening(e) for e in excluded}
    goals={intent(e) for e in excluded}
    for e in sorted(pool,key=lambda e:sha('example'+e.uid)):
        if len(reserved[e.name])>=20 or opening(e) in seen or intent(e) in goals:
            continue
        op,args=intent(e)
        receipt=execute(tables[op[0]],e.uid,op,args)
        assert receipt and set(e.reference)&set(receipt.rows)
        seen.add(opening(e))
        goals.add(intent(e))
        reserved[e.name].append(e)
    return dict(reserved)


def prepare(split):
    _,tables,es,_=record(split)
    if split=='train':
        banks=[bank([e for e in es if fold(e.uid)!=k],tables,[e for e in es if fold(e.uid)==k])
               for k in range(4)]
        queries=es
    else:
        banks=[bank(es,tables)]
        sample=[s for v in banks[0].values() for s in v]
        used={opening(e) for e in sample}
        targets={intent(e) for e in sample}
        queries=[e for e in es if opening(e) not in used and intent(e) not in targets]
    for k,b in enumerate(banks):
        sample=[s for v in b.values() for s in v]
        q=[e for e in queries if split!='train' or fold(e.uid)==k]
        assert not {opening(e) for e in q}&{opening(e) for e in sample}
        assert not {intent(e) for e in q}&{intent(e) for e in sample}
    keys=[{'.'.join(m):[e.uid for e in examples] for m,examples in sorted(b.items())} for b in banks]
    return dict(examples=keys,queries=[e.uid for e in queries],
                unseen=dict(Counter(e.name[0] for e in queries if e.group in ('development','new') and e.novel)))


def read(split):
    meta=json.loads((HERE/'split.json').read_text())[split]
    assert meta==prepare(split)
    with (WORK/(split+'-sop.pkl')).open('rb') as f:
        syntax,background=pickle.load(f)
    pool={e.uid:e for e in record(split)[2]}
    positions={uid:syntax[e.turns[0][1]] for uid,e in pool.items()}
    assert not background.keys()&positions.keys()
    positions.update({uid:syntax[t] for uid,t in background.items()})
    support=[{tuple(method.split('.')):[positions[k] for k in uids] for method,uids in b.items()}
             for b in meta['examples']]
    return positions,support,[pool[uid] for uid in meta['queries']]


if __name__=='__main__':
    all_splits={split:prepare(split) for split in ('train','dev','test')}
    for k,s in all_splits.items():
        print(k,len(s['queries']),sum(s['unseen'].values()),s['unseen'])
    (HERE/'split.json').write_text(json.dumps(all_splits,indent=1)+'\n')
