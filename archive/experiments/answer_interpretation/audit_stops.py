"""Post-run diagnosis of proposals replacing strict stops. No scores enter the agent."""
import argparse
from collections import Counter
import json
from multiprocessing import get_context

import torch

from grade_meaning import OUTPUT,KEYS,SEEDS,replayed,grade,STOP,EXACT,WRONG
from interpret_run import HERE,FIT,q,c,model,env,Interpreted,all_models
from simulate import public_choice
from score_actions import HEADER,publish,rows_from
from wirevm.tools.intervention import Kind

REPORT=HERE/'stops.json'
SIGNATURES=('service_id','roles_id','values_id','counts_only_id')
FIELDS=('dialogue','seed','exact','before','after','depth','early','method','changed',
        'bad_change','bad_untouched','wrong_existing','missing','added','corrected',
        'damaged','new_value','from_counts','available_before','outside_request','changed_without_correct',*SIGNATURES)
CATEGORIES=('exact','early','wrong_method','change_only','untouched_only','both','other')


def cohort(split):
    ref=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
    depth={r['dialogue']:r['depth'] for r in ref}
    changes={}
    for r in rows_from('answer-interpretation-'+split,q.load(OUTPUT)[split]['manifest'],KEYS):
        if r['arm']==1 and not r['reverse']:
            seq=changes.setdefault((r['dialogue'],r['seed']),[])
            assert len(seq)+1==r['position']
            seq.append([r[k] for k in KEYS[-4:]])
    for uid,width,paths in replayed(split,ref):
        for i,seed in enumerate(SEEDS):
            old=paths[2*i]
            new=old[:1]+changes.pop((uid,seed),old[1:])
            if grade(old,depth[uid],width)[1]!=STOP:
                continue
            final=grade(new,depth[uid],width)[1]
            if final in (WRONG,EXACT):
                yield uid,seed,old,new,depth[uid],int(final==EXACT)
    assert not changes


def inspect(job):
    uid,seed,old,new,depth,exact=job
    history=[env.opening(uid)]
    own=[]
    # A strict prefix consumes one recorded reply at a time. Reproduce both decisions.
    def replay(view,path):
        history[:]=[env.opening(uid)]
        own.clear()
        for j,(size,pick,kind,mask) in enumerate(path):
            menu=view.observe(history,own)
            assert len(menu.choices)==size and public_choice(menu,policies[seed])==pick
            act=menu.choices[pick]
            assert int(act.kind)+4*int(act.transactional)==kind
            if j<len(path)-1:
                assert mask==1<<j and act==c.records[uid][j].action
                own.append(act)
                history.append(env.response(uid,(j,)))
        return act
    assert replay(c.views[0],old).kind==Kind.STOP
    act=replay(interpreter,new)
    assert act.kind==Kind.OPERATION
    opts=c.views[0].project(history)
    d,=[v for v in opts.decisions if v.projection.contract.name==(act.service,act.method)]
    after,trace=interpreter.assignments(history,own,d)
    assert after==dict(act.arguments)
    changed=set(trace)
    assert changed=={k for k,v in after.items() if d.values.get(k)!=v}
    asked={k for a in own if a.service==act.service and a.kind==Kind.REQUEST for k in a.fields}
    offered=act in c.views[0].menu(history,own,opts).choices
    novel=sum(after[k] not in table.roles for k in changed)
    inferred=sum(all(w.channel=='table' for w in ms) for t,ms in trace.values())
    # Reveal the actual operation only after recreating the public proposal.
    (service,method),goal,_=c.p.ds[uid][2*depth-1][1]
    same=(service,method)==(act.service,act.method)
    early=len(new)<depth
    assert len(new)<=depth
    assert exact==int(not early and same and after==goal)
    rec=[uid,seed,exact,len(old),len(new),depth,int(early),int(same),len(changed)]
    if same:
        errors={k for k in set(after)|set(goal) if after.get(k)!=goal.get(k)}
        issues=errors-changed
        missing=set(goal)-set(after)
        extra=set(after)-set(goal)
        fixed=changed-errors
        damaged={k for k in errors&changed if d.values.get(k)==goal.get(k)}
        facts=(len(errors&changed),len(issues),len(issues-missing-extra),len(missing),
               len(extra),len(fixed),len(damaged),novel,inferred,int(offered),
               len(issues-asked),int(bool(changed) and not fixed))
    else:
        facts=(-1,)*7+(novel,inferred,int(offered),-1,-1)
    signatures=(act.service,tuple(sorted(changed)),tuple(sorted(after[k] for k in changed)),
                tuple(sorted(after[k] for k,(_,ms) in trace.items() if all(w.channel=='table' for w in ms))))
    return (*rec,*facts),signatures


def ordinals(batch):
    # Split-local identifiers preserve equality of signatures, without storing utterances or values.
    keys=[{} for _ in SIGNATURES]
    return [(*row,*(lookup.setdefault(v,len(lookup)) for lookup,v in zip(keys,sig,strict=True)))
            for row,sig in batch]


def category(r):
    if r['exact']:return 'exact'
    if r['early']:return 'early'
    if not r['method']:return 'wrong_method'
    if r['bad_change'] and r['bad_untouched']:return 'both'
    if r['bad_change']:return 'change_only'
    if r['bad_untouched']:return 'untouched_only'
    return 'other'


def summarize(split,rows,jobs):
    assert len(rows)==len(jobs)
    for r,(uid,seed,old,new,depth,exact) in zip(rows,jobs,strict=True):
        assert [r[k] for k in FIELDS[:6]]==[uid,seed,exact,len(old),len(new),depth]
        assert category(r)!='other'
        if r['method']:
            assert r['bad_change']+r['corrected']==r['changed']
            assert r['outside_request']<=r['bad_untouched']
    source=q.load(OUTPUT)[split]['transitions']['combined_vs_original']['historical'][STOP]
    assert [sum(1 for r in rows if r['exact']==v) for v in (0,1)]==[source[WRONG],source[EXACT]]
    report={}
    for k in CATEGORIES:
        group=[r for r in rows if category(r)==k]
        if not group:continue
        report[k]=dict(paired=len(group),dialogues=len({r['dialogue'] for r in group}),
                       later=sum(r['after']>r['before'] for r in group),
                       at_least_one={f:sum(r[f]>0 for r in group) for f in FIELDS[8:-len(SIGNATURES)]})
    for label in ('exact','wrong'):
        group=[r for r in rows if r['exact']==int(label=='exact')]
        report[label+'_distinct']=len({r['dialogue'] for r in group})
        exposure={}
        for name in SIGNATURES:
            cells=Counter({k:len({r['dialogue'] for r in group if r[name]==k}) for k in {r[name] for r in group}})
            exposure[name]=dict(distinct=len(cells),largest=max(cells.values(),default=0),
                                top_five=sum(n for _,n in cells.most_common(5)))
        report[label+'_concentration']=exposure
        report[label+'_unanimous']=sum(v==len(SEEDS) for v in Counter(r['dialogue'] for r in group).values())
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    if not verify:
        table,ranker=model()
        policies=dict(zip(SEEDS,all_models()[::2],strict=True))
    result=dict(source=q.sha(OUTPUT.read_bytes()),fit=q.sha(FIT.read_bytes()))
    for split in ('dev','test'):
        jobs=list(cohort(split))
        tag='answer-interpretation-stops-'+split
        if verify:
            digest=q.load(REPORT)[split]['manifest']
        else:
            env.setup(split)
            interpreter=Interpreted(c.views[0],table,ranker)
            with get_context('fork').Pool(10) as pool:
                data=ordinals(pool.map(inspect,jobs,chunksize=4))
            summarize(split,[dict(zip(FIELDS,row,strict=True)) for row in data],jobs)
            digest=publish('toolVSS/'+tag+'-v1',FIELDS,data)
        report=summarize(split,rows_from(tag,digest,FIELDS),jobs)
        result[split]=dict(report,manifest=digest)
        print(split,report,flush=True)
    if verify:
        assert q.load(REPORT)==result
    else:
        REPORT.write_text(json.dumps(result,indent=2)+'\n')
