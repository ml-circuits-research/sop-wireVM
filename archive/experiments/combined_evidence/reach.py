"""Upper bounds with no observed system text. A different selector can only choose what exists."""
import argparse
import json
from multiprocessing import get_context
import torch
import freeze_names as f
from hidden import publish,rows_from
from run import q, HERE, STORE, PLAN
from wirevm.tools.joint_transition import transitions

HEADER=('dialogue','calls','method_at_stop','original','alternative','union','last')


def trace(uid):
    turns=q.ds[uid]
    prefix=[]
    feasible=[True]*4
    total=0
    cause=0
    for j,(text,obs) in enumerate(turns):
        if j%2==0:
            prefix.append((text,q.syntax[text],None))
            continue
        if not obs:
            prefix.append(('',None,None))
            continue
        options=transitions(q.policy,prefix)
        edits=f.table.episode(prefix)
        alternate=f.table.alternate(prefix,edits,f.syntax.__getitem__)
        other=options if prefix==alternate else transitions(q.policy,prefix,binding_view=alternate)
        def complete(menu):
            return [menu.action(i) for i,d in enumerate(menu.decisions,2) if d.complete]
        proposals,secondary=complete(options),complete(other)
        goal=obs[:2]
        present=any(d.projection.contract.name==goal[0] for d in options.decisions)
        a,b=goal in proposals,goal in secondary
        total+=1
        feasible=[int(live and ok) for live,ok in zip(feasible,(present,a,b,a or b),strict=True)]
        if not feasible[-1]:
            cause=2 if present else 1
            break
        own=next(act for act in proposals+secondary if act==goal)
        prefix.append(('',None,(*own,obs[2])))
    return (uid,total,*feasible,cause)


def report(rows):
    assert all(a['union']==int(a['last']==0) and a['calls']>0 and
               max(a['original'],a['alternative'])<=a['union']<=a['method_at_stop'] for a in rows)
    return dict(n=len(rows),original=sum(a['original'] for a in rows),
                alternative=sum(a['alternative'] for a in rows),union=sum(a['union'] for a in rows),
                multiple=sum(a['union'] and a['calls']>1 for a in rows),
                method_absent=sum(a['last']==1 for a in rows),assignment_absent=sum(a['last']==2 for a in rows))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args=cli.parse_args()
    torch.set_num_threads(1)
    path=HERE/'reach.json'
    result=dict(protocol=PLAN,design=q.sha((HERE/'reach.md').read_bytes()))
    for split in ('dev','test'):
        tag='hidden-menu-'+split
        if args.verify:
            digest=q.load(path)[split]['manifest']
        else:
            f.setup(split)
            with get_context('fork').Pool(8) as pool:
                raw=pool.map(trace,q.ds,chunksize=5)
            digest=publish('toolVSS/'+tag+'-v1',HEADER,raw)
        rows=rows_from(tag,digest,HEADER)
        if not args.verify:
            assert raw==[tuple(r[k] for k in HEADER) for r in rows]
        result[split]=dict(report(rows),manifest=digest)
        print(split,result[split],flush=True)
    if args.verify:
        assert result==q.load(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
