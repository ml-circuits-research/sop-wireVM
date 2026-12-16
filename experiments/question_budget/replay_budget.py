"""Score learned questions using two hosts. Neither passes targets to the policy."""
from itertools import combinations
import json
from multiprocessing import get_context
from time import perf_counter
import numpy as np
import torch
from train_budget import HERE,STORE,PLAN,PASSES,load,q
from replay_sources import (r,p,models,Interventions,ConditionalReads,message,logs,bundle,plain,
                            alternatives,observation,request_index,rows_from,STRICT)
from wirevm.reading import Readings
from wirevm.tools.question_sources import addresses,menus,assigned,choose


CONTROL=12
DEST=STORE
FIELDS=('strict_steps','strict_end','steps','end','alternative','reverse_steps','reverse_end','reverse_alternative')
HEADER=('dialogue','depth','width',*(f'pass_{e}_{k}' for e in PASSES for k in FIELDS))
SOCIAL=('dialogue',*(f'pass_{e}' for e in PASSES))


def decisions(messages,own):
    history=[]
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    raw=r.view.policy.base.policy.catalog.encode(messages[-1][1])[0]
    if own:
        override=alternatives(r.view,messages,own,adapt).get('change')
        if override:
            return dict.fromkeys(PASSES,(None,override))
        opts,spaces=menus(r.actor,history)
        pairs,evidence=assigned([addresses(s,own) for s in spaces],linked,r.actor.boundary)
        features=np.concatenate((opts.features,np.asarray(evidence,np.float32)),axis=1)
        op=choose(r.actor,torch.from_numpy(raw)[None],features,pairs)
    else:
        decision=r.actor.propose(history)
        op=(decision.projection.contract.name,decision.values) if decision else None
    if op:
        return dict.fromkeys(PASSES,(op,None))
    menu=r.view.observe(messages,own)
    out={}
    for e in PASSES:
        k=request_index(questioners[e],raw,menu)
        out[e]=(None,menu.choices[k] if k else None)
    return out


def groups(steps,width):
    actions=[s.action for s in steps[:width]]
    for size in range(1,min(width,3)+1):
        for indices in combinations(range(width),size):
            if sum(len(actions[i].fields) for i in indices)<=3:
                yield bundle(actions,indices),indices


def reply(uid,indices):
    return observation([message(uid,j+1) for j in indices])


def surfaces():
    needed=set()
    for uid,n in widths.items():
        for _,parts in groups(records[uid],n):
            if len(parts)<2:
                continue
            for ix in (parts,parts[::-1]):
                text,sop=reply(uid,ix)
                edits=r.actor.names.edits(text,sop,2)
                if edits:
                    needed.add(r.actor.names.apply(text,edits))
    missing=sorted(needed-r.names.syntax.keys())
    reader=Readings("rvss")
    assert reader.cache_key==q.load(HERE.parent/'first_operation/test.json')['readings']['reader']
    extra=dict(zip(missing,reader.read(missing,jobs=8),strict=True))
    r.names.syntax.update(extra)
    return dict(n=len(extra),sha256=q.sha(json.dumps(extra).encode()))


@torch.inference_mode()
def live(uid):
    cache={}
    if not records:
        actions=decisions([message(uid,0)],[])
        return tuple(int(any(actions[e])) for e in PASSES)
    steps=records[uid]
    depth=len(steps)-1
    width=widths[uid]
    options=dict(groups(steps,width))
    assert len(options)==sum(1 for _ in groups(steps,width)) and width<=depth

    def run(epoch,flex,rev):
        left=list(range(depth))
        messages=[message(uid,0)]
        own=[]
        changed=False
        while True:
            key=tuple(messages),tuple(own)
            if key not in cache:
                cache[key]=decisions(messages,own)
            op,ask=cache[key][epoch]
            if op or not ask or not left:
                target=None if left else q.ds[uid][2*depth+1][1]
                return len(own),p.finish((op,ask),target),int(changed)
            current=left[0]
            if flex and current<width:
                indices=options.get(ask,())
                if not indices or not set(indices)<=set(left):
                    return len(own),r.DIFFERENT,int(changed)
            elif plain(steps[current]) and ask==steps[current].action:
                indices=(current,)
            else:
                return len(own),r.DIFFERENT,int(changed)
            changed |= indices!=(current,)
            left=[j for j in left if j not in indices]
            messages.append(reply(uid,indices[::-1] if rev else indices))
            own.append(ask)

    parts=[]
    for e in PASSES:
        strict=run(e,False,False)[:2]
        if e==CONTROL:
            old=ref[uid]
            assert strict==(old['aligned_obtained'],old['aligned_end']),(uid,strict,old)
        a=run(e,True,False)
        b=run(e,True,True)
        assert a[2]==b[2]
        if not a[2]:
            assert a[:2]==b[:2]==strict
        else:
            assert strict[1]==r.DIFFERENT
        parts.extend((*strict,*a,*b))
    return (uid,depth,width,*parts)


def panel(split):
    global records,widths,ref
    r.names.setup(split)
    r.view=Interventions(q.source('test' if split=='soda' else split)[0],q.policy,3)
    path=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(path.read_bytes())==q.load(r.PARENT)['file']['sha256']
    r.actor=ConditionalReads.load(path,q.policy,r.names.syntax.__getitem__)
    records={}
    extra=None
    if split!='soda':
        records={uid:steps for uid,_,steps in logs(split)}
        prev=q.load(HERE.parent/'question_sources/results.json')[split]['strict']
        ref={v['dialogue']:v for v in rows_from('question-sources-'+split+'-strict',prev['manifest'],STRICT)}
        old=q.load(HERE.parent/'independent_requests/results.json')[split]
        widths={v['dialogue']:v['width'] for v in rows_from('independent-requests-'+split,
                                                            old['manifest'],('dialogue','width'))}
        assert widths.keys()==ref.keys()==records.keys()==q.ds.keys()
        extra=surfaces()
    with get_context('fork').Pool(14) as pool:
        rows=pool.map(live,q.ds,chunksize=5)
    if split=='soda':
        rows=[(str(i),*x) for i,x in enumerate(rows)]
    raw=json.dumps(rows,separators=(',',':')).encode()
    (DEST/(split+'.json')).write_bytes(raw)
    return dict(n=len(rows),extra=extra,sha256=q.sha(raw))


if __name__=='__main__':
    torch.set_num_threads(1)
    questioners=load()
    _,linked=models()
    adapt={'change':p.models()['change']}
    meta=dict(plan=PLAN,fit=q.sha((HERE/'fit.json').read_bytes()),
              control=q.sha((HERE.parent/'question_sources/results.json').read_bytes()))
    start=perf_counter()
    for split in ('dev','test','soda'):
        meta[split]=panel(split)
        print(split,meta[split],round(perf_counter()-start,1),flush=True)
    (HERE/'sealed.json').write_text(json.dumps(meta,indent=2)+'\n')
