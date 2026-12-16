"""Private supplied-action check for order sensitivity. No navigation credit."""
import argparse
import json
from multiprocessing import get_context

import torch

from interpret_run import c,env,q,HERE,FIT,PLAN,model,Interpreted
from order_probe import KEYS as ORDER,PATH as REF
from score_actions import publish,rows_from

OUTPUT=HERE/'order.json'
ARMS=('original','typed','combined')
MEASURES=('forward','backward','same','corrected','damaged','still_wrong')
KEYS=('dialogue','forward','backward',*(a+'_'+k for a in ARMS for k in MEASURES))


def inspect(uid):
    steps=c.records[uid]
    n=env.width[uid]
    assert n>=2 and len(steps)==n+1
    def run(indices):
        history=[env.opening(uid)]+[env.response(uid,(i,)) for i in indices]
        own=[steps[i].action for i in indices]
        opts=c.views[0].project(history)
        return {d.projection.contract.name:(d.values,*(v.assignments(history,own,d)[0] for v in views))
                for d in opts.decisions}
    first,second=run(range(n)),run(range(n-1,-1,-1))
    # Only now reveal the endpoint.
    goal=steps[-1].action
    assert not goal.transactional
    wanted=dict(goal.arguments)
    key=goal.service,goal.method
    res=[uid,int(key in first),int(key in second)]
    for i in range(len(ARMS)):
        a,b=[row[key][i] if key in row else None for row in (first,second)]
        same=-1 if a is None or b is None else int(a==b)
        corrected=damaged=unresolved=0
        if a is not None:
            prior=first[key][0]
            for k in prior.keys() | a.keys():
                if a.get(k)!=prior.get(k):
                    if a.get(k)==wanted.get(k):
                        corrected+=1
                    elif prior.get(k)==wanted.get(k):
                        damaged+=1
                    else:
                        unresolved+=1
        res.extend((int(a==wanted),int(b==wanted),same,corrected,damaged,unresolved))
    return tuple(res)


def summary(rows,ref):
    assert len(rows)==len(ref)==len({r['dialogue'] for r in rows})
    for r,t in zip(rows,ref,strict=True):
        assert r['dialogue']==t['dialogue'] and r['original_same']==t['same_assignment']
        for d in ('forward','backward'):
            assert r[d]==t[d+'_nominated'] and r['original_'+d]==t[d+'_offered']
        for a in ARMS:
            assert (r[a+'_same']>=0)==bool(r['forward'] and r['backward'])
            assert r[a+'_forward']<=r['forward'] and r[a+'_backward']<=r['backward']
            if r[a+'_forward'] and r[a+'_backward']:
                assert r[a+'_same']==1
    report=dict(n=len(rows),comparable=sum(r['forward']*r['backward'] for r in rows))
    for a in ARMS:
        stats={k:sum(r[a+'_'+k] for r in rows) for k in MEASURES if k!='same'}
        stats['changed']=sum(r[a+'_same']==0 for r in rows)
        stats['both']=sum(r[a+'_forward']*r[a+'_backward'] for r in rows)
        report[a]=stats
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    if not verify:
        table,ranker=model()
    out=dict(design=PLAN,fit=q.sha(FIT.read_bytes()),reference=q.sha(REF.read_bytes()))
    for split in ('dev','test'):
        panel=rows_from('request-order-'+split,q.load(REF)[split]['manifest'],ORDER)
        tag='answer-interpretation-order-'+split
        if not verify:
            env.setup(split)
            views=[Interpreted(c.views[0],table,ranker,b) for b in (False,True)]
            with get_context('fork').Pool(12) as pool:
                data=pool.map(inspect,[r['dialogue'] for r in panel],chunksize=3)
            summary([dict(zip(KEYS,row,strict=True)) for row in data],panel)
            digest=publish('toolVSS/'+tag+'-v1',KEYS,data)
        else:
            digest=q.load(OUTPUT)[split]['manifest']
        report=summary(rows_from(tag,digest,KEYS),panel)
        out[split]=dict(report,manifest=digest)
        print(split,report,flush=True)
    if verify:
        assert q.load(OUTPUT)==out
    else:
        OUTPUT.write_text(json.dumps(out,indent=2)+'\n')
