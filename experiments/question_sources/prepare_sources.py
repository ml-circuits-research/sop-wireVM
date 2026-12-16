"""Pair a visible sequence of requests with replies. Only target construction consults the call."""
from itertools import permutations
import json
from multiprocessing import get_context
import numpy as np
import torch

from inspect_sources import HERE,STORE,q
from prepare_pending import logs,joint,bundle,plain
from collect_changes import associations
from menus import pack
from wirevm.tools.joint_transition import bind
from wirevm.tools.operation_changes import ObservationFrame
from wirevm.tools.question_sources import addresses

PLAN=q.sha((HERE/'protocol.md').read_bytes())


def paths(steps,extra):
    questions=[s.action for s in steps[:-1]]
    n=len(questions)
    yield 0,tuple(range(n)),questions
    if extra:
        for i,order in enumerate(permutations(range(n)),1):
            yield i,order,[bundle(questions,order[j:]) for j in range(n)]


@torch.inference_mode()
def example(uid):
    fold=pack.side(uid)
    policy=pack.parent.policies[fold]
    machine=policy.base.policy.dialogue.interpreter
    steps,extra=records[uid]
    messages=[]
    for j in range(len(steps)):
        text=pack.ds[uid][2*j][0]
        messages.append((text,pack.syntax[text],None))
    operation,target,_=pack.ds[uid][2*len(steps)-1][1]
    c=policy.base.policy.catalog.methods[policy.base.policy.catalog.indices[operation]]
    assert not c.transactional
    out=[]
    for variant,order,asked in paths(steps,extra):
        history=[messages[0]]
        for j in order:
            history.extend([('',None,None),messages[j+1]])
        decision,_=bind(policy,history,machine.context(history),c,None)
        space=ObservationFrame(policy,history,tables[fold]).project(decision)
        x=addresses(space,asked)
        y=space.targets(target)
        visible=[i if a.key not in target or i else -100 for a,i in zip(space.axes,y,strict=True)]
        assert all(a.values[j]==target.get(a.key) for a,j in zip(space.axes,visible,strict=True) if j>=0)
        assert np.array_equal(x.features[:,:space.features.shape[1]],space.features)
        out.append((uid,variant,len(asked),x.features,x.sizes,visible,space.features.shape[1]))
    return out


if __name__=='__main__':
    torch.set_num_threads(1)
    pack.init('train')
    tables=[associations(i) for i in (0,1)]
    records={uid:(steps,joint(turns,steps)) for uid,turns,steps in logs('train')
             if len(steps)>1 and steps[-1].action and not steps[-1].action.transactional
             and all(map(plain,steps[:-1]))}
    print('readable requests',len(records),flush=True)
    inputs,labels,counts,keys=[],[],[],[]
    widths=set()
    with get_context('fork').Pool(14) as pool:
        for tasks in pool.imap(example,sorted(records),chunksize=6):
            for uid,variant,n,x,sizes,y,base in tasks:
                widths.add(base)
                inputs.append(x)
                labels.extend(y)
                counts.extend(sizes)
                keys.append((uid,variant,n,len(sizes)))
    data=np.concatenate(inputs)
    assert len(widths)==1 and len(data)==sum(counts) and np.isfinite(data).all()
    rows=[(uid,v,n,i,l,j) for (uid,v,n,_),seq in zip(keys,
          np.split(np.array(list(zip(counts,labels))),np.cumsum([k[-1] for k in keys])[:-1]),strict=True)
          for i,(l,j) in enumerate(seq.tolist())]
    raw=json.dumps(rows,separators=(',',':')).encode()
    (STORE/'training.json').write_bytes(raw)
    path=STORE/'training.npz'
    np.savez(path,x=data,sizes=counts,y=labels,roles=[k[-1] for k in keys])
    report=dict(plan=PLAN,dialogues=len(records),cases=len(keys),roles=len(counts),missing=labels.count(-100),
                base=widths.pop(),width=data.shape[1],values=len(data),source=q.sha(path.read_bytes()),labels=q.sha(raw))
    (HERE/'training.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
