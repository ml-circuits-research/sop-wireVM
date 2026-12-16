"""Construct reply transitions from observed questions and disjoint, whole reply groups."""
import json
from itertools import permutations
from multiprocessing import get_context
from time import perf_counter

import numpy as np
import torch

from availability import HERE,STORE,q,logs,independent,plain
from menus import pack
from wirevm.tools.intervention import Act,Interventions
from wirevm.tools.pending_fields import observe


PLAN=q.sha((HERE/'protocol.md').read_bytes())


def bundle(questions,remaining):
    selected=[questions[i] for i in remaining]
    service=selected[0].service
    if any(s.service!=service for s in selected):
        raise ValueError('mixed services')
    return Act.ask(service,[k for s in selected for k in s.fields])


def joint(turns,steps):
    return independent(turns,steps) and sum(len(s.action.fields) for s in steps[:-1])<=3


def paths(questions):
    n=len(questions)
    seen=set()
    for order in permutations(range(n)):
        for j in range(n):
            prefix=order[:j+1]
            if prefix in seen:
                continue
            seen.add(prefix)
            current=bundle(questions,order[j:])
            if len(current.fields)>1:
                yield prefix,current,bundle(questions,order[j+1:]) if j+1<n else None


def target(ask,missing):
    if missing is None:
        return 0
    assert ask.service==missing.service and set(missing.fields)<set(ask.fields)
    return sum(1<<i for i,k in enumerate(ask.fields) if k in missing.fields)


def sequence(uid):
    steps,ind=training[uid]
    for i,s in enumerate(steps[:-1]):
        if not plain(s):
            break
        if len(s.action.fields)>1:
            yield 0,tuple(range(i+1)),s.action,None
    if ind:
        yield from ((1,*r) for r in paths([s.action for s in steps[:-1]]))


@torch.inference_mode()
def project(uid):
    view=views[pack.side(uid)]
    def message(i):
        text=pack.ds[uid][2*i][0]
        return text,pack.syntax[text]
    rows=[]
    for simulated,seq,question,need in sequence(uid):
        messages=[message(0)]+[message(i+1) for i in seq]
        reply=observe(view,messages,question)
        y=target(question,need)
        assert reply.request(y)==need
        code=sum((j+1)*(8**i) for i,j in enumerate(seq)) if simulated else len(seq)
        rows.append(((uid,simulated,code,len(question.fields),y),reply.features,reply.boundary))
    return rows


if __name__=='__main__':
    torch.set_num_threads(1)
    t=perf_counter()
    pack.init('train')
    schema=q.source('train')[0]
    views=[Interventions(schema,p,3) for p in pack.parent.policies]
    training={uid:(steps,joint(turns,steps)) for uid,turns,steps in logs('train')}
    assert set(training)==set(pack.ds)
    ids=[uid for uid in pack.ds if next(sequence(uid),None)]
    print('start',len(ids),round(perf_counter()-t,2),flush=True)
    labels,features=[],[]
    boundary=None
    with get_context('fork').Pool(14) as pool:
        for j,result in enumerate(pool.imap(project,ids,chunksize=8),1):
            for row,feat,b in result:
                if boundary is None:
                    boundary=b
                assert b==boundary
                labels.append(row)
                features.append(feat)
            if j%1000==0:
                print(j,len(labels),round(perf_counter()-t,2),flush=True)
    meta=q.load(HERE/'availability.json')['train']['counts']
    assert sum(not r[1] for r in labels)==meta['joint_questions']
    assert len({r[0] for r in labels if r[1]})==meta['joint']
    x=np.zeros((len(labels),3,features[0].shape[1]),np.float32)
    for i,feat in enumerate(features):
        x[i,:len(feat)]=feat
    assert np.isfinite(x).all()
    data=STORE/'training.npy'
    np.save(data,x,allow_pickle=False)
    blob=json.dumps(labels,separators=(',',':')).encode()
    (STORE/'training.json').write_bytes(blob)
    stats=dict(plan=PLAN,features=q.sha(data.read_bytes()),labels=q.sha(blob),
               messages=len(labels),dialogues=len(ids),simulated=sum(r[1] for r in labels),
               followups=sum(r[-1]>0 for r in labels),width=x.shape[-1],boundary=boundary)
    (HERE/'training.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats)
