"""Enumerate executable alternatives on training dialogues and retain their actual menus."""
import argparse
import hashlib
from itertools import groupby
from multiprocessing import get_context
import json

import numpy as np
import torch

import independence as env
from independence import c,q,HERE,STORE,PLAN,Kind
from score_actions import publish,rows_from

TAG = 'independent-requests-train'
TRAIN = HERE/'training.json'
EXTRA = STORE/'alternative.bin'
HEADER = ('dialogue','width','route','position','sources','actions','choice','offset')
# A route is identified by the order and grouping of original sources, including the endpoint.


def explore(uid):
    steps = c.records[uid]
    n = env.width[uid]
    root = tuple(range(len(steps)))
    features = []
    complete = []
    seen = set()
    def visit(left,history,own,prefix,changed):
        menu = c.position(uid,history,own)
        options = env.branches(steps,n,left,menu.choices)
        loc = len(features)
        features.append(menu.features)
        seen.add(loc)
        for pick,taken in options.items():
            action = menu.choices[pick]
            assert pick and action.follows(own[-1] if own else None)
            todo = env.consume(left,taken)
            diff = changed or taken!=(left[0],)
            path = prefix+[(loc,pick,sum(1<<i for i in taken))]
            if not todo:
                assert action.kind==Kind.OPERATION and action==steps[-1].action
                if diff:
                    complete.append(path)
            else:
                assert action.kind in (Kind.REQUEST,Kind.CONFIRM)
                visit(todo,history+[env.response(uid,taken)],own+[action],path,diff)
    visit(root,[env.opening(uid)],[],[],False)
    used = {j for path in complete for j,_,_ in path}
    return uid,len(seen),complete,{j:features[j] for j in sorted(used)}


def validate(rows):
    counts = dict(dialogues=0,eligible=0,augmented=0,original=0,variants=0,positions=0,
                  changed_opening=0,merged=0,only_permuted=0,recovered=0)
    unique = {}
    for uid,group in groupby(rows,key=lambda r:r['dialogue']):
        counts['dialogues']+=1
        routes = [list(seq) for _,seq in groupby(group,key=lambda r:r['route'])]
        base = routes[0]
        width = base[0]['width']
        counts['eligible']+=int(width>1)
        counts['original']+=len(base)
        counts['augmented']+=int(len(routes)>1)
        counts['variants']+=len(routes)-1
        counts['recovered']+=int(len(routes)>1 and not base[-1]['choice'])
        patterns = set()
        for j,trace in enumerate(routes):
            consumed = 0
            for i,r in enumerate(trace):
                assert r['position']==i and r['route']==j and r['width']==width
                assert 0<=r['choice']<r['actions'] and r['offset']>=0
                mask = r['sources']
                assert mask>=0 and not consumed & mask
                consumed |= mask
                if not j:
                    assert mask==(1<<i if r['choice'] else 0) and (r['choice'] or i==len(trace)-1)
                else:
                    assert r['choice'] and mask
                    if mask>>width:
                        assert mask.bit_count()==1 and consumed&(consumed+1)==0
                    assert unique.setdefault(r['offset'],r['actions'])==r['actions']
            pattern = tuple(t['sources'] for t in trace)
            assert pattern not in patterns
            patterns.add(pattern)
            if j:
                assert width>=2 and consumed&(consumed+1)==0 and consumed.bit_length()>width
                counts['positions']+=len(trace)
                counts['changed_opening']+=pattern[0]!=1
                combined = any(m.bit_count()>1 for m in pattern)
                counts['merged']+=combined
                counts['only_permuted']+=not combined
    offset=0
    for start,count in sorted(unique.items()):
        assert start==offset
        offset+=count
    return dict(counts,distinct=len(unique),rows=offset)


def collect():
    env.setup('train')
    x,groups,_ = c.load('train')
    assert list(c.p.ds)==[r[0] for r in groups]
    jobs = [uid for uid in c.p.ds if env.width[uid]]
    seen=offset=base=0
    data = []
    checksum=hashlib.sha256()
    with get_context('fork').Pool(14) as pool, EXTRA.open('wb') as io:
        it = pool.imap(explore,jobs,chunksize=2)
        for uid,depth,_,positions in groups:
            n = env.width[uid]
            for i,(size,k,*_) in enumerate(positions):
                data.append((uid,n,0,i,1<<i if k else 0,size,k,base))
                base+=size
            if not n:
                continue
            tag,count,paths,features = next(it)
            assert tag==uid
            seen+=count
            index={}
            for j,matrix in features.items():
                assert matrix.shape[1]==x.shape[1] and matrix.dtype==x.dtype and np.isfinite(matrix).all()
                index[j]=offset
                if j==0:
                    assert np.array_equal(matrix,x[base-sum(t[0] for t in positions):][:len(matrix)])
                chunk = matrix.tobytes()
                checksum.update(chunk)
                io.write(chunk)
                offset+=len(matrix)
            for route,path in enumerate(paths,1):
                assert sum(mask for _,_,mask in path)==(1<<depth)-1
                for i,(j,k,mask) in enumerate(path):
                    data.append((uid,n,route,i,mask,len(features[j]),k,index[j]))
            if len(data)//1000!=(len(data)-len(positions)-sum(map(len,paths)))//1000:
                print(uid,len(data),seen,offset,flush=True)
        assert next(it,None) is None and base==len(x)
    rows=[dict(zip(HEADER,r,strict=True)) for r in data]
    stats=validate(rows)
    assert stats['rows']==offset
    digest=publish('toolVSS/'+TAG+'-v1',HEADER,data)
    report=dict(plan=PLAN,base=q.sha((c.HERE/'train.json').read_bytes()),visits=seen,
                manifest=digest,sha256=checksum.hexdigest(),**stats)
    TRAIN.write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


def load():
    meta=q.load(TRAIN)
    assert meta['plan']==PLAN and meta['base']==q.sha((c.HERE/'train.json').read_bytes())
    table=rows_from(TAG,meta['manifest'],HEADER)
    assert all(meta[k]==v for k,v in validate(table).items())
    return table


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    torch.set_num_threads(1)
    if not cli.parse_args().verify:
        collect()
    print(validate(load()),flush=True)
