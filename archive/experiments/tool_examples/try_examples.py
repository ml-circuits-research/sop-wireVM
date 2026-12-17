"""Evaluate adaptation from examples without handing service IDs to the learner."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from multiprocessing import get_context
import pickle
import sys
import numpy as np
import torch

from reserve import HERE,STORE,read,sha
from episodes import record
import context as ctx
import dialogues as host
from verify_dialogues import measure, counts
from transfer_metrics import contrast,important
from wirevm.tools.usage_examples import ExampleIndex
from wirevm.tools.verified_actions import Effects,actions
from wirevm.tools.active_goal import Continuity

ARMS=('base','empty','five','twenty','permuted')


@lru_cache(512)
def menu(messages,own):
    return actions(ctx.b.r.actor,ctx.b.linked,host.inputs(messages),own)


@lru_cache(512)
def belongs(opening):
    return guard.membership([ctx.syntax[opening]])>=.5


def decide(arm,messages,own):
    if not own and not belongs(messages[0]):
        return None,None,0.,()
    choices,x=menu(tuple(messages),tuple(own))
    if not choices:
        return None,None,0.,()
    if arm=='base':
        model=baseline
    else:
        sop=ctx.syntax[messages[0]]
        methods=[c.method for c in choices]
        if arm=='permuted':
            methods=[remap.get(m,m) for m in methods]
        ix=indexes[5 if arm=='five' else 20]
        extra=ix.evidence(sop,methods)
        if arm=='empty':
            extra=np.zeros_like(extra)
        x=np.column_stack((x,extra))
        model=learned
    pick,scores=model.decide(choices,x)
    ranking=tuple(sorted(zip(choices,scores),key=lambda a:-a[1]))
    call,ask=pick.action() if pick else (None,None)
    return call,ask,max(scores),ranking


@torch.inference_mode()
def case(e):
    return {k:host.conversation(e,k,decide) for k in ARMS}


@torch.inference_mode()
def background(uid):
    results={}
    for k in ARMS:
        call,ask,_,_=decide(k,[ctx.noise[uid]],[])
        results[k]='call' if call else 'ask' if ask else 'stop'
    return uid,results


def run(split):
    global baseline,learned,guard,indexes,remap
    syntax,banks,es=read(split)
    schema,host.tables,_,_=record(split)
    ctx.init(split,schema)
    indexes={n:ExampleIndex(banks[0],n) for n in (5,20)}
    order=sorted(banks[0],key=lambda k:sha('permute'+repr(k)))
    remap=dict(zip(order,order[1:]+order[:1]))
    assert all(k!=v for k,v in remap.items()) and set(remap.keys())==set(remap.values())
    baseline=host.load_model()
    path=STORE/'examples.npz'
    assert sha256(path.read_bytes()).hexdigest()==json.loads((HERE/'fit.json').read_text())['sha256']
    learned=Effects.load(path)
    guard=Continuity.load('models/toolVSS/continuity.npz')
    menu.cache_clear()
    belongs.cache_clear()
    with get_context('fork').Pool(12) as p:
        runs=p.map(case,es,chunksize=4)
        noise=p.map(background,ctx.noise,chunksize=10)
    with (STORE/(split+'.pkl')).open('wb') as f:
        pickle.dump((runs,noise),f)


def score(split):
    _,tables,_,_=record(split)
    _,_,es=read(split)
    with (STORE/(split+'.pkl')).open('rb') as f:
        runs,noise=pickle.load(f)
    rows=[]
    for e,t in zip(es,runs,strict=True):
        assert all(r['session']==e.uid for r in t.values())
        rows.append((e,{k:measure(e,k,r,[],tables) for k,r in t.items()},t))
    if split=='test':
        from verify_dialogues import read as original
        _,prev,prior_noise=original(split)
        old={e.uid:t['guarded'] for e,m,t in prev}
        for e,_,r in rows:
            assert r['base']==old[e.uid],e.uid
        assert dict((i,r['base']) for i,r in noise)==dict((i,r['guarded']) for i,r in prior_noise)
    return rows,noise


def summarize(split):
    rows,noise=score(split)
    def metrics(sub):
        d={}
        for a in ARMS:
            s=counts(sub,a)
            for k in ('pairs','paired','controls','holding'):
                del s[k]
            d[a]=s
        return d
    unseen=[r for r in rows if important(r[0])]
    groups={'all':rows,'unseen':unseen}
    if split=='test':
        groups['fresh']=[r for r in unseen if r[0].group=='new']
    results={}
    for key,g in groups.items():
        d=metrics(g)
        for a in ARMS:
            print(split,key,a,*(d[a][k] for k in ('n','clean','wrong','wrong_shown','repeated','stop')),flush=True)
        for ref in ('base','permuted','empty','five'):
            d['twenty_vs_'+ref]=contrast(g,'twenty',ref)
        results[key]=d
    results['services']={s:metrics([r for r in unseen if r[0].name[0]==s])
                         for s in sorted({e.name[0] for e,_,_ in unseen})}
    results['background']={a:dict(Counter(m[a] for _,m in noise)) for a in ARMS}
    (HERE/(split+'.json')).write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    split=sys.argv[1]
    assert split in ('dev','test')
    run(split)
    summarize(split)
