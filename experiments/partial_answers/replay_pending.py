"""Offer one whole answer at a time. Only the private checker can see the remaining messages."""
import argparse
from itertools import permutations
import json
from multiprocessing import get_context
from time import perf_counter

import torch
from wirevm.tools.pending_fields import alternatives
from wirevm.tools.message_batch import observation
from wirevm.tools.intervention import Interventions
from wirevm.tools.conditional_reads import ConditionalReads
from score_changes import rows_from
import combined_replies as combined
import replay_replies as r
from fit_pending import models,MODES,PLAN,HERE,STORE,q
from prepare_pending import logs,joint,bundle,plain

ARMS=('parent','unassigned',*MODES)
STRICT=('dialogue',*(m+'_'+x for m in ARMS for x in ('steps','end')))
BRANCH=('dialogue','order','size','new','opening','forced_read','available',
        *(m+'_'+x for m in ARMS for x in ('matched','end','overasked','full')))
SPLITS=('dev','test')
only_stop=False
folder=STORE


def decision(messages,own):
    """The policy interface has no episode, source count or simulator argument."""
    call,requests=r.choose(messages,own,['coordinates'])
    main=call,requests.get('coordinates')
    if only_stop and main!=(None,None):
        return dict.fromkeys(ARMS,main)
    revised=alternatives(r.view,messages,own,adapt)
    return {k:(None,revised[k]) if k in revised else main for k in ARMS}


def message(uid,j):
    text=q.ds[uid][2*j][0]
    return text,q.syntax[text]


def finish(action,expected):
    read,ask=action
    if read is not None:
        return r.CORRECT if expected and read==expected[:2] else r.WRONG
    return r.DIFFERENT if ask else r.STOP


@torch.inference_mode()
def historical(uid):
    observations,own,results=[],[],{}
    while len(results)<len(ARMS):
        j=len(own)
        observations.append(message(uid,j))
        answers=decision(observations,own)
        step=records[uid][j]
        call=q.ds[uid][2*j+1][1]
        released=None
        for k,action in answers.items():
            if k in results:
                continue
            if action[1] and plain(step) and action[1]==step.action:
                released=action[1]
            else:
                results[k]=(j,finish(action,call))
        if released:
            own.append(released)
    old=previous[uid]
    assert results['parent']==(old['coordinates_obtained'],old['coordinates_end'])
    assert all((j>0)==(results['parent'][0]>0) for j,_ in results.values())
    return (uid,*(x for k in ARMS for x in results[k]))


@torch.inference_mode()
def branch(uid):
    initial=message(uid,0)
    first=decision([initial],[])
    assert len(set(a[1] for a in first.values()))==1
    group=[s.action for s in records[uid][:-1]]
    n=len(group)
    union=bundle(group,range(n))
    actual=first['parent'][1]==union
    expected=q.ds[uid][2*n+1][1]
    assert expected and not q.methods[expected[0]].transactional
    novel=int(expected[0][0] not in known)
    record=combined_records[uid]
    assert record['eligible'] and record['all_coordinates']==int(actual)
    rows=[]
    # Common histories are evaluated once. Branches after a mismatch are private controls only.
    cache={}
    whole={}
    for ix,rev in enumerate((False,True)):
        order=range(n-1,-1,-1) if rev else range(n)
        parts=[message(uid,i+1) for i in order]
        out=decision([initial,observation(parts)],[union])
        whole[ix]={k:finish(v,expected) for k,v in out.items()}
        if actual:
            code=record['reverse' if rev else 'original']
            assert code==(1 if whole[ix]['parent']==r.CORRECT else 2 if whole[ix]['parent']==r.WRONG else 0)
    for ordinal,order in enumerate(permutations(range(n))):
        observations=[initial]
        own=[union]
        outcomes={}
        available=True
        for j,i in enumerate(order):
            observations.append(message(uid,i+1))
            path=order[:j+1]
            if path not in cache:
                answers=decision(observations,own)
                offered=set(r.view.observe(observations,own).choices) if j<n-1 else set()
                cache[path]=(answers,offered)
            answers,offered=cache[path]
            # Only after all actors have chosen does the checker consult the next target.
            if j==n-1:
                for k,action in answers.items():
                    if k not in outcomes:
                        repeated=int(bool(action[1] and action[1].service==union.service and
                                          set(action[1].fields)&set(union.fields)))
                        outcomes[k]=(j,finish(action,expected),repeated)
                full=int(finish(answers['parent'],expected)==r.CORRECT)
                break
            next_request=bundle(group,order[j+1:])
            available&=next_request in offered
            for k,action in answers.items():
                if k in outcomes:
                    continue
                if action[1]!=next_request:
                    surplus=int(bool(action[1] and action[1].service==union.service and
                                 set(action[1].fields)&(set(union.fields)-set(next_request.fields))))
                    outcomes[k]=(j,finish(action,None),surplus)
            # Only survivors see another reply. The same forced path supplies the read ceiling.
            own.append(next_request)
        merged={k:int(all(whole[j][k]==r.CORRECT for j in (0,1))) for k in ARMS}
        rows.append((uid,ordinal,n,novel,int(actual),full,int(available),
                     *(v for k in ARMS for v in (*outcomes[k],merged[k]))))
    return rows


def panel(split):
    global records,previous,known,combined_records
    r.names.setup(split)
    known={s['service_name'] for s in q.source('train')[0]}
    r.view=Interventions(q.source(split)[0],q.policy,3)
    parent=q.load(r.PARENT)
    bundle_path=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(bundle_path.read_bytes())==parent['file']['sha256']
    r.actor=ConditionalReads.load(bundle_path,q.policy,r.names.syntax.__getitem__)
    previous={v['dialogue']:v for v in combined.original(split)}
    records={}
    cases=[]
    for uid,turns,steps in logs(split):
        records[uid]=steps
        if joint(turns,steps):
            cases.append(uid)
    assert len(cases)==q.load(HERE/'availability.json')[split]['counts']['joint']
    result=q.load(r.HERE/'combined.json')[split]
    combined_records={v['dialogue']:v for v in rows_from('combined-replies-'+split,result['manifest'],combined.HEADER)}
    combined.width=combined.depth={uid:len(records[uid])-1 for uid in cases}
    extra=combined.complete_cache()
    r.names.syntax.update(extra)
    with get_context('fork').Pool(14) as pool:
        paths=[v for g in pool.imap(branch,sorted(cases),chunksize=3) for v in g]
        strict=pool.map(historical,q.ds,chunksize=5)
    report=dict(extra=q.sha(json.dumps(extra).encode()))
    for name,data in (('strict',strict),('branch',paths)):
        raw=json.dumps(data,separators=(',',':')).encode()
        (folder/(split+'-'+name+'.json')).write_bytes(raw)
        report[name]=dict(n=len(data),sha256=q.sha(raw))
    return report


if __name__=='__main__':
    torch.set_num_threads(1)
    parser=argparse.ArgumentParser()
    parser.add_argument('--only-stop',action='store_true')
    only_stop=parser.parse_args().only_stop
    if only_stop:
        folder=STORE/'abstention'
        folder.mkdir(exist_ok=True)
    adapt=models()
    r.trained=r.models()
    stats=dict(plan=PLAN,columns=dict(strict=STRICT,branch=BRANCH),fit=q.sha((HERE/'fit.json').read_bytes()),
               previous=q.sha((r.HERE/'results.json').read_bytes()))
    t=perf_counter()
    for split in SPLITS:
        stats[split]=panel(split)
        print(split,stats[split],round(perf_counter()-t,2),flush=True)
    if only_stop:
        stats['exploratory']=q.sha((HERE/'abstention.md').read_bytes())
    path=HERE/('sealed-stop.json' if only_stop else 'sealed.json')
    path.write_text(json.dumps(stats,indent=2)+'\n')
