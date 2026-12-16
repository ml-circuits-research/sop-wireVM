"""How often is the requested information relevant even when the host has no reply?"""
import json
from multiprocessing import get_context
import torch
from replay_budget import HERE,STORE,r,q,logs,groups,message,Interventions,ConditionalReads
from replay_budget import request_index,load

HEADER=('dialogue','kind','requested','overlap','elsewhere','available')


@torch.inference_mode()
def opening(uid):
    text,sop=message(uid,0)
    if actor.propose([(text,sop,None)]):
        return uid,1,0,0,0,0
    menu=view.observe([(text,sop)],[])
    k=request_index(nets,q.policy.base.policy.catalog.encode(sop)[0],menu)
    if not k:
        return uid,0,0,0,0,0
    ask=menu.choices[k]
    # Only the evaluator inspects the subsequent demonstrated requests.
    req=[a.action for a in steps[uid][:-1]]
    known={(a.service,key) for a in req for key in a.fields}
    desired={(ask.service,key) for key in ask.fields}
    supported=ask in dict(groups(steps[uid],widths[uid])) if widths[uid] else ask==req[0]
    return uid,2,len(desired),len(known&desired),int(ask.service not in {a.service for a in req}),int(supported)


def panel(split):
    global steps,actor,view,widths
    r.names.setup(split)
    view=Interventions(q.source(split)[0],q.policy,3)
    path=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(path.read_bytes())==q.load(r.PARENT)['file']['sha256']
    actor=ConditionalReads.load(path,q.policy,r.names.syntax.__getitem__)
    from score_budget import limits
    keys=list(q.ds)
    allowed={uid for uid,perm,_,_ in limits(split,keys) if perm}
    steps={uid:s for uid,_,s in logs(split) if len(s)>1 and uid in allowed}
    raw=(STORE/(split+'.json')).read_bytes()
    assert q.sha(raw)==q.load(HERE/'sealed.json')[split]['sha256']
    observed={v[0]:v for v in json.loads(raw) if v[0] in steps}
    widths={uid:v[2] for uid,v in observed.items()}
    with get_context('fork').Pool(12) as pool:
        items=pool.map(opening,observed,chunksize=5)
    for uid,kind,n,matched,elsewhere,answered in items:
        steps_taken,end=observed[uid][13:15]
        assert answered==int(steps_taken>0)
        if not answered:
            assert end==(r.STOP,r.WRONG,r.DIFFERENT)[kind]
    blob=json.dumps(items,separators=(',',':')).encode()
    (STORE/(split+'-opening.json')).write_bytes(blob)
    return dict(sha256=q.sha(blob),n=len(items))


if __name__=='__main__':
    torch.set_num_threads(1)
    nets=load()[12]
    result={}
    for split in ('dev','test'):
        result[split]=panel(split)
        print(split,result[split],flush=True)
    (HERE/'opening.json').write_text(json.dumps(result,indent=2)+'\n')
