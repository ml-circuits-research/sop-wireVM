"""Compute the same combined policy on observed prefixes and from a blank system channel."""
import os
from pathlib import Path
from multiprocessing import get_context
from time import perf_counter
import json
import torch

import freeze_names as f
from hidden import q,PARENT
from wirevm.tools.active_goal import Continuity
from wirevm.tools.joint_transition import TransitionScorer
from wirevm.tools.shared_names import interpretations

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['CDATA'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
ARMS=('retained','early','evidence','membership','combined')
SPLITS=('dev','test','soda')


def init(split):
    global judge,continuity
    f.setup(split)
    weights=Path(os.environ['JDATA'])/'joint.npz'
    assert q.sha(weights.read_bytes())==q.load(PARENT/'fit.json')['joint']['sha256']
    judge=TransitionScorer.load(weights)
    file=HERE.parents[1]/'models/toolVSS/continuity.npz'
    assert q.sha(file.read_bytes())==q.load(HERE.parent/'active_goal/fit.json')['models']['history']['sha256']
    continuity=Continuity.load(file)


def decision(prefix):
    base,alt,ix,actions,edits=interpretations(q.policy,f.scorer,f.table,prefix,f.syntax.__getitem__)
    active=any(o for _,_,o in prefix)
    require=bool(actions[2])
    prudent=not require or judge.pick(alt)>=2
    admitted=not require or active or continuity.membership([s for _,s,_ in prefix])>=.5
    def option(menu,i):
        if i<2:
            return 0 if menu.serial else menu.move
        step=menu.decisions[i-2].projection.movement
        return 1 if step is None else step
    return (actions[0],actions[2]),(option(base,ix[0]),option(alt,ix[2])),int(prudent),int(admitted)


def choices(old,early,p,m):
    return old,early,early if p else None,early if m else None,early if p and m else None


def user_path(uid):
    series=q.ds[uid]
    live=[True]*(len(ARMS)+1)
    hidden,recorded,rows=[],[],[]
    for t in range(0,len(series),2):
        user=(series[t][0],q.syntax[series[t][0]],None)
        recorded.append(user)
        (old,new),(a,b),p,m=decision(recorded)
        shadow=None
        if any(live):
            hidden.append(user)
            assert all(not s and not sop for s,sop,_ in hidden[1::2])
            (prior,later),_,guard,member=decision(hidden) if t else ((old,new),None,p,m)
            shadow=(prior,later,guard,member)
        rows.append((old,new,a,b,p,m,shadow))
        text,obs=series[t+1]
        if text is not None:
            recorded.append((text,q.syntax[text],obs))
        if shadow is not None:
            # An oracle branch can withhold extra calls, but can never invent or change a call.
            target=obs[:2] if obs else None
            proposed=(*choices(*shadow),later if obs else None)
            for j,act in enumerate(proposed):
                live[j]=live[j] and act==target
            if any(live):
                own=proposed[live.index(True)]
                assert all(not keep or act==own for act,keep in zip(proposed,live,strict=True))
                hidden.append(('',None,(*own,obs[2]) if own else None))
    return rows


if __name__=='__main__':
    torch.set_num_threads(1)
    report=dict(protocol=PLAN,arms=ARMS)
    for split in SPLITS:
        start=perf_counter()
        init(split)
        rows=[]
        with get_context('fork').Pool(14) as pool:
            for i,group in enumerate(pool.imap(user_path,q.ds,chunksize=5),1):
                rows.append(group)
                if i%500==0:
                    print(split,i,round(perf_counter()-start,2),flush=True)
        blob=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
        (STORE/(split+'.json')).write_bytes(blob)
        report[split]=dict(n=len(rows),sha256=q.sha(blob),order=q.sha(json.dumps(list(q.ds)).encode()))
        print(split,report[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(report,indent=2)+'\n')
