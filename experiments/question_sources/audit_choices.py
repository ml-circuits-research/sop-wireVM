"""Post-hoc attribution of first read failures after autonomously elicited answers."""
from collections import Counter
from itertools import groupby,permutations
import json
import numpy as np
import torch

from replay_sources import (HERE,models,BRANCH,rows_from,r,q,p,Interventions,
                            ConditionalReads,logs,bundle,message,alternatives)
from wirevm.tools.question_sources import addresses,assigned,menus,ranked_choices,selected


def final(messages,questions):
    history=[]
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    opts,spaces=menus(actor,history)
    pairs,evidence=assigned([addresses(s,questions) for s in spaces],linked,actor.boundary)
    point=torch.from_numpy(actor.parent.base.policy.catalog.encode(history[-1][1])[0])[None]
    raw,priced=ranked_choices(actor,point,np.concatenate((opts.features,np.asarray(evidence,np.float32)),axis=1))
    override=alternatives(view,messages,questions,adapt).get('change')
    return pairs,raw,priced,bool(override)


def report(split):
    global actor,view
    r.names.setup(split)
    view=Interventions(q.source(split)[0],q.policy,3)
    path=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(path.read_bytes())==q.load(r.PARENT)['file']['sha256']
    actor=ConditionalReads.load(path,q.policy,r.names.syntax.__getitem__)
    records={uid:steps for uid,_,steps in logs(split)}
    metrics=q.load(HERE/'results.json')[split]['branch']
    ledger=rows_from('question-sources-'+split+'-branch',metrics['manifest'],BRANCH)
    cases=Counter()
    failures=Counter()
    vetoes=Counter()
    for uid,g in groupby(ledger,key=lambda row:row['dialogue']):
        rows=list(g)
        if not all(t['opening'] and t['aligned_matched']==t['n']-1 for t in rows):
            continue
        groups=[s.action for s in records[uid][:-1]]
        n=len(groups)
        complete=all(t['aligned_assignment'] for t in rows)
        offered=True
        reasons=set()
        blocked=set()
        for row,order in zip(rows,permutations(range(n)),strict=True):
            messages=[message(uid,0)]+[message(uid,i+1) for i in order]
            questions=[bundle(groups,order[i:]) for i in range(n)]
            pairs,raw,priced,override=final(messages,questions)
            method,args,_=q.ds[uid][2*n+1][1]
            def correct(d):
                return d is not None and d.complete and d.projection.contract.name==method and d.values==args
            assert any(correct(pair.revised) for pair in pairs)==row['aligned_assignment']
            offered &= any(correct(pair.revised) or correct(pair.original) for pair in pairs)
            assert (not override and correct(selected(pairs,priced)))==row['aligned_read']
            if not override and raw>=2 and priced==0:
                proposal=selected(pairs,raw)
                if proposal.projection.contract.transactional:
                    blocked.add('transaction')
                else:
                    blocked.add('correct' if correct(proposal) else 'wrong')
            if complete and not row['aligned_read']:
                if override:
                    reason='pending_request'
                elif raw==0:
                    reason='waiting_wins'
                elif raw==1:
                    reason='unavailable_or_tie_wins'
                elif correct(selected(pairs,raw)):
                    assert priced==0
                    reason='price_blocks_correct'
                else:
                    reason='other_assignment_wins'
                reasons.add(reason)
                failures[reason]+=1
        cases['reached']+=1
        vetoes['+'.join(sorted(blocked)) if blocked else 'none']+=1
        cases['either_assignment_exact']+=int(offered)
        cases['revised_exact']+=int(complete)
        if complete:
            cases['+'.join(sorted(reasons)) if reasons else 'success']+=1
    assert cases['reached']==metrics['all_requests']['counts'][2]
    assert cases['revised_exact']==metrics['assigned_after_requests']['counts'][2]
    assert cases['success']==metrics['complete']['counts'][2]
    return dict(dialogues=dict(sorted(cases.items())),failed_orders=dict(sorted(failures.items())),
                blocked_by_dialogue=dict(sorted(vetoes.items())))


if __name__=='__main__':
    torch.set_num_threads(1)
    adapt={'change':p.models()['change']}
    _,linked=models()
    with torch.inference_mode():
        result={s:report(s) for s in p.SPLITS}
    result['results']=q.sha((HERE/'results.json').read_bytes())
    print(result)
    (HERE/'choices.json').write_text(json.dumps(result,indent=2)+'\n')
