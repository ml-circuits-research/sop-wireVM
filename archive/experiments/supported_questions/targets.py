"""Find all movements with a supported next observation at each recorded training position."""
from collections import Counter
import argparse
import json
from multiprocessing import get_context
import os
from pathlib import Path

import numpy as np
import torch

from simulate import env,c,q,eligible,Kind
from score_actions import publish,rows_from

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['EDATA'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
TRAIN=HERE/'training.json'
TAG='supported-questions-train'
KEYS=('dialogue','position','row','width','size','historical','choices')


def inspect(job):
    uid,records=job
    steps=c.records[uid]
    history,own=[env.opening(uid)],[]
    n=env.width[uid]
    out=[]
    for j,(pos,offset,size,target) in enumerate(records):
        if j>=n or not target:
            break
        menu=c.position(uid,history,own)
        assert len(menu.choices)==size and menu.choices[target]==steps[j].action
        assert np.array_equal(x[offset:offset+size],menu.features)
        left=tuple(range(j,len(steps)))
        options=env.branches(steps,n,left,menu.choices)
        assert options.get(target)==(j,)
        direct={i:take for i,a in enumerate(menu.choices) if (take:=eligible(steps,n,left,a))}
        assert options==direct
        assert all(menu.choices[i].kind==Kind.REQUEST for i in options)
        if len(options)>1:
            out.append((uid,j,pos,n,size,target,sum(1<<i for i in options)))
        history.append(env.response(uid,(j,)))
        own.append(menu.choices[target])
    return out


def index(groups):
    pos=offset=0
    for uid,depth,new,seq in groups:
        records=[]
        for size,target,*_ in seq:
            records.append((pos,offset,size,target))
            pos+=1
            offset+=size
        yield uid,records


def summary(rows):
    counts=Counter()
    assert rows and len({r['row'] for r in rows})==len(rows)
    for r in rows:
        assert 0<=r['position']<r['width'] and r['width']>=2 and r['historical']
        bits=r['choices']
        assert bits.bit_count()>1 and bits&1==0 and bits>>r['historical']&1 and bits.bit_length()<=r['size']
        counts[bits.bit_count()]+=1
    return dict(positions=len(rows),dialogues=len({r['dialogue'] for r in rows}),
                openings=sum(r['position']==0 for r in rows),
                extra=sum(r['choices'].bit_count()-1 for r in rows),
                size={str(k):v for k,v in sorted(counts.items())})


def data():
    meta=q.load(TRAIN)
    assert meta['design']==PLAN and meta['parent']==q.sha((c.HERE/'train.json').read_bytes())
    rows=rows_from(TAG,meta['manifest'],KEYS)
    assert summary(rows)==meta['counts']
    return rows


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    torch.set_num_threads(1)
    if not cli.parse_args().verify:
        env.setup('train')
        x,groups,_=c.load('train')
        jobs=[(uid,rows) for uid,rows in index(groups) if env.width[uid]]
        with get_context('fork').Pool(14) as pool:
            out=[z for rows in pool.imap(inspect,jobs,chunksize=5) for z in rows]
        counts=summary([dict(zip(KEYS,r,strict=True)) for r in out])
        digest=publish('toolVSS/'+TAG+'-v1',KEYS,out)
        report=dict(design=PLAN,parent=q.sha((c.HERE/'train.json').read_bytes()),
                    manifest=digest,counts=counts,blocks=len(jobs))
        TRAIN.write_text(json.dumps(report,indent=2)+'\n')
    print(summary(data()))
