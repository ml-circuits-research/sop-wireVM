"""Compare unmodified observations and a provisional focus without narrowing future history."""
import json
from multiprocessing import get_context
from time import perf_counter
import torch
from learn import trained,HERE,STORE,PLAN,WEIGHTS,q
from hidden import selector
from wirevm.tools.result_focus import frame,hypothesis
from wirevm.tools.joint_transition import transitions

ARMS=('retained','first',*WEIGHTS)
SPLITS=('dev','test','soda')


def action(prefix):
    opts=transitions(q.policy,prefix)
    j=decider.pick(opts)
    proposal=opts.action(j)
    if j<2:
        key=0 if opts.serial else opts.move
    else:
        local=opts.decisions[j-2].projection.movement
        key=1 if local is None else local
    return proposal,key


def step(prefix):
    original=action(prefix)
    position=frame(prefix)
    if position is None:
        return [original]*len(ARMS)
    index,rows,features=position
    chosen=[-1,0,*(model.pick(features) for model in scorers)]
    variants={-1:original}
    for j in sorted(set(chosen)-{-1}):
        variants[j]=action(hypothesis(prefix,index,rows[j]))
    return [variants[j] for j in chosen]


def episode(uid):
    turns=q.ds[uid]
    observed,hidden=[],[]
    active=[True]*len(ARMS)
    out=[]
    has_call=False
    for t in range(0,len(turns),2):
        text=turns[t][0]
        user=(text,q.syntax[text],None)
        observed.append(user)
        current=step(observed)
        altered=None
        if any(active):
            hidden.append(user)
            if not has_call:
                # A result frame cannot exist before the first accepted operation.
                altered=[action(hidden)]*len(ARMS) if t else current
            else:
                altered=step(hidden)
        out.append([current,altered])
        text,obs=turns[t+1]
        if text is not None:
            observed.append((text,q.syntax[text],obs))
        if altered:
            goal=obs[:2] if obs else None
            active=[l and a==goal for l,(a,_) in zip(active,altered,strict=True)]
            if any(active):
                own=altered[active.index(True)][0]
                assert all(not l or a==own for l,(a,_) in zip(active,altered,strict=True))
                has_call |= bool(own)
                hidden.append(('',None,(*own,obs[2]) if own else None))
    return out


if __name__=='__main__':
    torch.set_num_threads(1)
    scorers=list(trained())
    decider=selector()
    book=dict(protocol=PLAN,arms=ARMS,fit=q.sha((HERE/'fit.json').read_bytes()))
    for split in SPLITS:
        start=perf_counter()
        q.setup(split)
        rows=[]
        with get_context('fork').Pool(14) as pool:
            for i,group in enumerate(pool.imap(episode,q.ds,chunksize=6),1):
                rows.append(group)
                if i%500==0:
                    print(split,i,round(perf_counter()-start,1),flush=True)
        blob=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
        (STORE/(split+'-rollout.json')).write_bytes(blob)
        book[split]=dict(n=len(rows),sha256=q.sha(blob),order=q.sha(json.dumps(list(q.ds)).encode()))
        print(split,book[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(book,indent=2)+'\n')
