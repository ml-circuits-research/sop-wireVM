"""Hold the actor fixed except for visible information in its assignment scorer."""
from itertools import permutations
from multiprocessing import get_context
from time import perf_counter
import json

import torch
import replay_pending as p
from replay_pending import r,q,combined,Interventions,ConditionalReads,message
from fit_sources import PLAN,HERE,STORE,models
from prepare_pending import logs,joint,bundle,plain
from score_changes import rows_from
from wirevm.tools.pending_fields import alternatives
from wirevm.tools.message_batch import observation
from wirevm.tools.question_coordinates import request_index
from wirevm.tools.question_sources import compare

ARMS=('parent','masked','aligned','shifted')
STRICT=('dialogue',*(m+'_'+field for m in ARMS for field in ('obtained','end')))
BRANCH=('dialogue','order','n','opening',*(m+'_'+field for m in ARMS for field in (
    'assignment','read','matched','end','full')))
PREVIOUS=HERE.parent/'partial_answers'


def decision(messages,own):
    if not own:
        call,requests=r.choose(messages,own,['coordinates'])
        return [(call,requests.get('coordinates'),{})]*len(ARMS)
    history=[]
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    options=compare(r.actor,history,own,masked,aligned)
    override=alternatives(r.view,messages,own,adapt).get('change')
    next_request=None
    if override is None and any(op is None for op,_ in options):
        menu=r.view.observe(messages,own)
        point=r.view.policy.base.policy.catalog.encode(messages[-1][1])[0]
        idx=request_index(r.trained['coordinates'],point,menu)
        if idx:
            next_request=menu.choices[idx]
    return [(None,override,values) if override else
            (op,None if op else next_request,values) for op,values in options]


@torch.inference_mode()
def historical(uid):
    seen,own,ends=[],[],{}
    while len(ends)<len(ARMS):
        j=len(own)
        seen.append(message(uid,j))
        actions=decision(seen,own)
        step=records[uid][j]
        target=q.ds[uid][2*j+1][1]
        released=None
        for k,(op,ask,_) in enumerate(actions):
            if k in ends:
                continue
            if ask and plain(step) and ask==step.action:
                released=ask
            else:
                ends[k]=(j,p.finish((op,ask),target))
        if released:
            own.append(released)
    old=strict[uid]
    assert ends[0]==(old['change_steps'],old['change_end'])
    assert all(item==ends[2] for k,item in ends.items() if k==3 and item[0]<=1)
    return (uid,*(v for i in range(len(ARMS)) for v in ends[i]))


@torch.inference_mode()
def branch(uid):
    seen=message(uid,0)
    first=decision([seen],[])[0][1]
    groups=[s.action for s in records[uid][:-1]]
    n=len(groups)
    question=bundle(groups,range(n))
    started=int(first==question)
    expected=q.ds[uid][2*n+1][1]
    name,args=expected[:2]
    together=[1]*len(ARMS)
    for seq in (range(n),reversed(range(n))):
        merged=observation([message(uid,i+1) for i in seq])
        for k,(op,_,_) in enumerate(decision([seen,merged],[question])):
            together[k]&=int(op==expected[:2])
    rows=[]
    prior={}
    for ordinal,order in enumerate(permutations(range(n))):
        messages,own,failed=[seen],[question],{}
        reads=[]
        for j,i in enumerate(order):
            messages.append(message(uid,i+1))
            key=order[:j+1]
            if key not in prior:
                prior[key]=decision(messages,own)
            actions=prior[key]
            if j==n-1:
                for k,(op,ask,proposal) in enumerate(actions):
                    matched,end=failed.get(k,(j,p.finish((op,ask),expected)))
                    reads.extend((int(proposal.get(name)==args),int(op==expected[:2]),matched,end,together[k]))
                break
            wanted=bundle(groups,order[j+1:])
            for k,(op,ask,_) in enumerate(actions):
                if k not in failed and ask!=wanted:
                    failed[k]=(j,p.finish((op,ask),None))
            # After divergence, only the forced diagnostic can use the recorded continuation.
            own.append(wanted)
        row=(uid,ordinal,n,started,*reads)
        before=branches[uid,ordinal]
        assert started==before['opening']
        assert reads[2:5]==[before['change_matched'],before['change_end'],before['change_full']]
        assert reads[14]==reads[19]
        rows.append(row)
    return rows


def panel(split):
    global strict,branches,records
    r.names.setup(split)
    r.view=Interventions(q.source(split)[0],q.policy,3)
    path=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(path.read_bytes())==q.load(r.PARENT)['file']['sha256']
    r.actor=ConditionalReads.load(path,q.policy,r.names.syntax.__getitem__)
    records={}
    cases=[]
    for uid,turns,steps in logs(split):
        records[uid]=steps
        if joint(turns,steps):
            cases.append(uid)
    previous=q.load(PREVIOUS/'results.json')[split]
    def rows(key,header):
        return rows_from('partial-answers-'+split+'-'+key,previous[key]['manifest'],header)
    strict={v['dialogue']:v for v in rows('strict',p.STRICT)}
    branches={(v['dialogue'],v['order']):v for v in rows('branch',p.BRANCH)}
    combined.depth=combined.width={uid:len(records[uid])-1 for uid in cases}
    extra=combined.complete_cache()
    assert q.sha(json.dumps(extra).encode())==q.load(PREVIOUS/'sealed.json')[split]['extra']
    r.names.syntax.update(extra)
    with get_context('fork').Pool(14) as pool:
        partial=[v for b in pool.imap(branch,sorted(cases),chunksize=3) for v in b]
        natural=pool.map(historical,q.ds,chunksize=6)
    report={}
    for label,data in (('branch',partial),('strict',natural)):
        raw=json.dumps(data,separators=(',',':')).encode()
        (STORE/(split+'-'+label+'.json')).write_bytes(raw)
        report[label]=dict(n=len(data),sha256=q.sha(raw))
    return report


if __name__=='__main__':
    torch.set_num_threads(1)
    start=perf_counter()
    r.trained=r.models()
    adapt={'change':p.models()['change']}
    masked,aligned=models()
    results=dict(plan=PLAN,fit=q.sha((HERE/'fit.json').read_bytes()),previous=q.sha((PREVIOUS/'results.json').read_bytes()),
                 columns=dict(strict=STRICT,branch=BRANCH))
    for split in p.SPLITS:
        results[split]=panel(split)
        print(split,results[split],round(perf_counter()-start,1),flush=True)
    (HERE/'sealed.json').write_text(json.dumps(results,indent=2)+'\n')
