"""Collect evidence at the terminal choices actually reached by each selector."""
import argparse
from collections import Counter
import json
from multiprocessing import get_context

import numpy as np
import torch

from half_policies import c,q,HERE,STORE,FOLDS,PLAN,models
from build_translations import load
from interpret_run import model,Interpreted,all_models,SEEDS
from score_actions import publish,rows_from
from wirevm.tools.intervention import Kind
from wirevm.tools.proposal_evidence import consider,describe

TRAIN=HERE/'training.json'
HEADER=('dialogue','seed','depth','new','position','kind','status','menu','picked','candidate',
        'correct','roles','comparable','defects','opening')
STOP,UNKNOWN,WRONG,EXACT=range(4)
TAG='proposal-evidence-train'
FEATURES=STORE/'train.npz'


def collect(uid):
    steps=c.records.get(uid,())
    fold=c.p.side(uid) if training else 0
    agent=observers[fold]
    store={}
    outputs=[]
    def run(seed,actor):
        history,own=[],[]
        for i in range(max(1,len(steps))):
            t=c.p.ds[uid][2*i][0]
            history.append((t,c.p.syntax[t]))
            if i not in store:
                store[i]=agent.observe(history,own)
            menu=store[i]
            scores,_=actor.decide(menu)
            pick,index=consider(menu,own,scores)
            choice=menu.choices[pick]
            kind=int(choice.kind)+4*int(choice.transactional)
            if not i:
                opening=pick
            proposal=menu.choices[index] if index else None
            x=None
            if index:
                x=describe(agent,history,own,menu,scores,index)
            # The host sees the reference only after this action is fixed.
            if choice.kind in (Kind.REQUEST,Kind.CONFIRM):
                assert index==0
                if steps and c.match(menu.choices,steps[i])==pick:
                    own.append(choice)
                    continue
                outcome=UNKNOWN
            elif not pick:
                outcome=STOP
            else:
                assert choice.kind==Kind.OPERATION and choice.follows(own[-1] if own else None)
                outcome=EXACT if steps and c.match(menu.choices,steps[i])==pick else WRONG
            comparable=errors=0
            correct=-1
            if x is not None:
                assert steps and i>0
                correct=int(c.match(menu.choices,steps[i])==index)
                if steps[i].kind==Kind.OPERATION:
                    (s,m),values,_=c.p.ds[uid][2*i+1][1]
                    comparable=int((proposal.service,proposal.method)==(s,m))
                    if comparable:
                        actual=dict(proposal.arguments)
                        errors=sum(1<<j for j,k in enumerate(x.keys) if values.get(k)!=actual.get(k))
                        assert correct==int(errors==0)
                if pick:
                    assert pick==index and correct==int(outcome==EXACT)
            novel=int(bool(steps) and c.p.ds[uid][2*len(steps)-1][1][0][0] in c.unseen)
            return ((uid,seed,len(steps),novel,i+1,kind,outcome,len(menu.choices),pick,index,
                     correct,len(x.keys) if x else 0,comparable,errors,opening),x)
        raise ValueError('unterminated path')
    for seed,actor in actors[fold].items():
        outputs.append(run(seed,actor))
    return outputs


def setup(split):
    global training,observers,actors
    training=split=='train'
    c.init(split)
    actors,observers=[],[]
    if training:
        for fold in (0,1):
            actor,net=models(fold)
            observers.append(Interpreted(c.views[fold],load(fold),net))
            actors.append({fold:actor})
    else:
        observers=[Interpreted(c.views[0],*model())]
        actors=[dict(zip(SEEDS,all_models()[::2],strict=True))]


def cases(split):
    setup(split)
    with get_context('fork').Pool(14) as pool:
        for group in pool.imap(collect,c.p.ds,chunksize=10):
            yield from group


def summarize(rows):
    counts=Counter()
    for r in rows:
        assert r['seed']==c.p.side(r['dialogue'])
        counts['dialogues']+=1
        counts['replies']+=r['position']-1
        counts['intervened']+=r['position']>1
        counts['multiple']+=r['position']>2
        if r['candidate']:
            assert r['position']>1 and r['kind'] in (0,3) and r['picked'] in (0,r['candidate'])
            assert r['defects']<1<<r['roles'] and r['correct']==int(r['comparable'] and not r['defects'])
            group='proposed' if r['picked'] else 'stopped'
            counts['examples']+=1
            counts[group]+=1
            counts[group+'_exact']+=r['correct']
            counts['comparable']+=r['comparable']
            counts['fields']+=r['roles']*r['comparable']
            counts['defects']+=r['defects'].bit_count()
        else:
            assert r['correct']==-1 and not r['roles']
    assert counts['dialogues']==len({r['dialogue'] for r in rows})==16142
    return dict(counts)


def data():
    report=q.load(TRAIN)
    assert report['design']==PLAN and report['generation']==q.sha(FOLDS.read_bytes())
    rows=rows_from(TAG,report['manifest'],HEADER)
    assert summarize(rows)==report['counts']
    return [r for r in rows if r['candidate']]


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    torch.set_num_threads(1)
    if cli.parse_args().verify:
        print('verified',len(data()))
    else:
        rows,contexts,roles=[],[],[]
        for row,x in cases('train'):
            rows.append(row)
            if x is not None:
                contexts.append(x.context)
                roles.append(x.roles)
            if len(rows)%2000==0:
                print(len(rows),len(contexts),flush=True)
        counts=summarize([dict(zip(HEADER,t,strict=True)) for t in rows])
        assert counts['examples']==len(contexts)
        a,b=np.stack(contexts),np.concatenate(roles)
        assert np.isfinite(a).all() and np.isfinite(b).all()
        np.savez(FEATURES,context=a,roles=b)
        digest=publish('toolVSS/'+TAG+'-v1',HEADER,rows)
        report=dict(design=PLAN,generation=q.sha(FOLDS.read_bytes()),manifest=digest,counts=counts,
                    shapes=[list(a.shape),list(b.shape)],features=q.sha(FEATURES.read_bytes()))
        print(report,flush=True)
        TRAIN.write_text(json.dumps(report,indent=2)+'\n')
        data()
