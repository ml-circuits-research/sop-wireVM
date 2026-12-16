"""Incremental read-only replay. A second message has to follow the agent's own question."""
import json
from multiprocessing import get_context
from time import perf_counter
import numpy as np
import torch

from fit_actions import models as earlier
from fit_questions import MODES,models,PLAN,HERE,STORE,q
from trace_access import PARENT,episodes,plain,Kind
from menus import names
from wirevm.tools.intervention import Interventions
from wirevm.tools.conditional_reads import ConditionalReads
from wirevm.tools.question_coordinates import request_index

ARMS=('silent','previous',*MODES)
SPLITS=('dev','test','soda')
COLUMNS=('obtained','end','same_service','overlap')
HEADER=('dialogue','depth','plain','new','transaction','uninterrupted',
        *(mode+'_'+key for mode in ARMS for key in COLUMNS))
CORRECT,WRONG,DIFFERENT,STOP=range(4)


def choose(messages,asks,active):
    history=[]
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    read=actor.propose(history)
    if read:
        assert read.complete and not read.projection.contract.transactional
        return (read.projection.contract.name,read.values),{}
    menu=view.observe(messages,asks)
    point=view.policy.base.policy.catalog.encode(messages[-1][1])[0]
    out={}
    for mode in active:
        if mode=='silent':
            continue
        if mode=='previous':
            logits=prior.decide(menu)[0]
            best=np.flatnonzero(logits==logits.max())
            k=int(best[0]) if len(best)==1 else 0
        else:
            k=request_index(trained[mode],point,menu)
        candidate=menu.choices[k]
        if candidate.kind==Kind.REQUEST:
            out[mode]=candidate
    return None,out


@torch.inference_mode()
def episode(uid):
    messages,asked,results=[],[],{}
    while len(results)<len(ARMS):
        j=len(asked)
        text=q.ds[uid][2*j][0]
        messages.append((text,q.syntax[text]))
        active=[mode for mode in ARMS if mode not in results]
        read,requests=choose(messages,asked,active)
        # The host may now examine this action's support in the record.
        step=records[uid][j] if records else None
        call=q.ds[uid][2*j+1][1]
        assert bool(call)==bool(step and step.kind==Kind.OPERATION)
        released=None
        for mode in active:
            request=requests.get(mode)
            same=overlap=0
            if read is not None:
                end=CORRECT if call and read==call[:2] else WRONG
            elif request is None:
                end=STOP
            elif step and plain(step) and request==step.action:
                if released:
                    assert request==released
                released=request
                continue
            else:
                end=DIFFERENT
                if step and plain(step):
                    same=int(request.service==step.action.service)
                    overlap=int(same and bool(set(request.fields)&set(step.action.fields)))
            results[mode]=(j,end,same,overlap)
        if released is not None:
            asked.append(released)
    depth=plain_count=new=tx=all_plain=0
    if records:
        steps=records[uid]
        depth=next(k for k,s in enumerate(steps) if s.kind==Kind.OPERATION)
        plain_count=sum(map(plain,steps[:depth]))
        all_plain=int(depth==plain_count)
        method=q.ds[uid][2*depth+1][1][0]
        new=int(method[0] not in known)
        tx=int(q.methods[method].transactional)
    return (uid,depth,plain_count,new,tx,all_plain,*(v for mode in ARMS for v in results[mode]))


def assemble(split):
    global records,view,actor,known
    names.setup(split)
    catalog=q.source('test' if split=='soda' else split)[0]
    known={s['service_name'] for s in q.source('train')[0]}
    records=dict(episodes(split)) if split!='soda' else {}
    assert not records or set(q.ds)==set(records)
    view=Interventions(catalog,q.policy,3)
    actor=ConditionalReads.load(bundle,q.policy,names.syntax.__getitem__)
    with get_context('fork').Pool(14) as pool:
        rows=[(str(i) if split=='soda' else uid,*parts)
              for i,(uid,*parts) in enumerate(pool.imap(episode,q.ds,chunksize=5))]
    raw=json.dumps(rows,separators=(',',':')).encode()
    (STORE/(split+'.json')).write_bytes(raw)
    return dict(sha256=q.sha(raw),n=len(rows))


if __name__=='__main__':
    torch.set_num_threads(1)
    bundle=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(bundle.read_bytes())==q.load(PARENT)['file']['sha256']
    prior=tuple(earlier())[1]
    trained=models()
    meta=dict(plan=PLAN,fit=q.sha((HERE/'fit.json').read_bytes()),
              parent=q.sha(PARENT.read_bytes()),columns=HEADER,
              prior=q.sha((HERE.parent/'matched_interventions/fit.json').read_bytes()))
    start=perf_counter()
    for name in SPLITS:
        meta[name]=assemble(name)
        print(name,meta[name],round(perf_counter()-start,1),flush=True)
    (HERE/'sealed.json').write_text(json.dumps(meta,indent=2)+'\n')
