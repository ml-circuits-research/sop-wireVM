"""Compare the same evidence under different partitions and orderings before the call."""
import argparse
from multiprocessing import get_context
import json
import torch

import independence as env
from independence import c,q,HERE,Kind,Act
from simulate import public_choice
from learn_routes import policies,FIT
from score_actions import publish,rows_from

STAGES=('script','nominated','all_values','offered','prior','trained','pooled')
ROUTES=('forward','backward','group','reversed_group')
KEYS=('dialogue','block','fields',*(a+'_'+b for a in ROUTES for b in STAGES),
      'same_assignment','same_group_assignment','same_partition_assignment')
PATH=HERE/'order.json'


def inspect(uid):
    steps=c.records[uid]
    n=env.width[uid]
    target=steps[-1].action
    roles=[key for step in steps[:n] for key in step.action.fields]
    view=c.views[0]
    def run(group,rev):
        if group and len(roles)>c.MAX_FIELDS:
            return [-1]*len(STAGES),None
        history,own=[env.opening(uid)],[]
        available=True
        sets=[]
        groups=[tuple(range(n))] if group else [(i,) for i in range(n)]
        for take in groups[::-1] if rev else groups:
            opts=view.project(history)
            menu=view.menu(history,own,opts)
            sets.append(opts)
            fields=[k for i in take for k in steps[i].action.fields]
            ask=Act.ask(steps[take[0]].action.service,fields)
            available &= ask in menu.choices
            own.append(ask)
            history.append(env.response(uid,take,rev))
        opts=view.project(history)
        menu=view.menu(history,own,opts)
        chosen=[menu.choices[public_choice(menu,model)] for model in pair]
        # Scoring begins here.
        def locate(options):
            return next((d for d in options.decisions
                         if d.projection.contract.name==(target.service,target.method)),None)
        def support(decision):
            if not decision:
                return set()
            return {(k,cell.value) for k,grid in decision.projection.grid.items() for cell in grid}|set(decision.values.items())
        d=locate(opts)
        required=set(target.arguments)
        local=support(d)
        pooled=local.union(*(support(locate(stage)) for stage in sets))
        ready=target in menu.choices
        assert ready==bool(d and d.values==dict(target.arguments))
        return list(map(int,(available,d is not None,d is not None and required<=local,ready,
                             *(a==target for a in chosen),d is not None and required<=pooled))),d.values if d else None
    traces,selected=zip(*(run(group,reverse) for group in (False,True) for reverse in (False,True)))
    def same(i,j):
        a,b=selected[i],selected[j]
        return -1 if a is None or b is None else int(a==b)
    return (uid,n,len(roles),*(v for t in traces for v in t),same(0,1),same(2,3),same(0,2))


def summary(rows):
    results={}
    assert len({r['dialogue'] for r in rows})==len(rows)
    for r in rows:
        assert r['fields']>=r['block']>=2
        for prefix in ROUTES:
            script,method,grid,offered,p,t,pooled=(r[prefix+'_'+k] for k in STAGES)
            if prefix in ROUTES[2:] and r['fields']>c.MAX_FIELDS:
                assert max(script,method,grid,offered,p,t,pooled)==-1
            else:
                assert 0<=max(p,t)<=offered<=grid<=pooled<=method<=1
    for a,b,key in ((0,1,'same_assignment'),(2,3,'same_group_assignment'),(0,2,'same_partition_assignment')):
        left,right=ROUTES[a],ROUTES[b]
        panel=[r for r in rows if r[right+'_script']>=0]
        for name,base in (('all',panel),('both_offered',[r for r in panel if r[left+'_script'] and r[right+'_script']])):
            common=[r for r in base if r[key]>=0]
            totals=dict(n=len(base),comparable=len(common),changed=sum(1-r[key] for r in common))
            for k in STAGES:
                pairs=[(r[left+'_'+k],r[right+'_'+k]) for r in base]
                totals[k]=dict(first=sum(x for x,y in pairs),second=sum(y for x,y in pairs),
                               both=sum(x and y for x,y in pairs),either=sum(x or y for x,y in pairs))
            results[left+'_vs_'+right+'_'+name]=totals
    return results


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    out=dict(plan=q.sha((HERE/'order.md').read_bytes()),fit=q.sha(FIT.read_bytes()))
    for split in ('dev','test'):
        tag='request-order-'+split
        if not verify:
            env.setup(split)
            pair=policies()
            jobs=[uid for uid,n in env.width.items() if n and len(c.records[uid])==n+1
                  and c.records[uid][-1].action and not c.records[uid][-1].action.transactional]
            with get_context('fork').Pool(14) as pool:
                data=pool.map(inspect,jobs,chunksize=3)
            summary([dict(zip(KEYS,r,strict=True)) for r in data])
            digest=publish('toolVSS/'+tag+'-v1',KEYS,data)
        else:
            digest=q.load(PATH)[split]['manifest']
        results=summary(rows_from(tag,digest,KEYS))
        out[split]=dict(results,manifest=digest)
        print(split,results['forward_vs_backward_all'],flush=True)
    if verify:
        assert q.load(PATH)==out
    else:
        PATH.write_text(json.dumps(out,indent=2)+'\n')
