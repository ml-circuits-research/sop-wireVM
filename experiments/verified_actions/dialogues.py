"""Same actor interfaces in historical, autonomous and off-topic controls."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from multiprocessing import get_context
import pickle
from time import perf_counter

import torch

from episodes import WORK, HERE, record
from outcome import check
import context as ctx
from wirevm.tools.ask_required import required, first_read
from wirevm.tools.intervention import Act, Kind
from wirevm.tools.verified_actions import Effects, actions

OLD='current'
BASIC='required'
CUTS=(.50,.70,.85,.90,.95,.98,.99,.995)
LIMIT=4


def inputs(history):
    return [(text,ctx.syntax[text]) for text in history]


@lru_cache(512)
def plan(arm,history,own):
    messages=inputs(history)
    if arm==OLD:
        call,ask=ctx.b.decisions(messages,own)[12]
        return call,ask,1.,()
    if arm==BASIC:
        view=ctx.b.r.view
        call,ask=required(view,first_read(view,messages[0]),messages,own,False)
        return call,ask,1.,()
    menu,features=actions(ctx.b.r.actor,ctx.b.linked,messages,own)
    pick,scores=model.decide(menu,features,threshold=0.)
    if pick is None:
        return None,None,0.,()
    ranking=sorted(zip(menu,scores),key=lambda item:-item[1])
    call,ask=pick.action()
    return call,ask,max(scores),tuple(ranking)


def decide(arm,messages,own):
    op,ask,p,menu=plan(arm if isinstance(arm,str) else 'effects',tuple(messages),tuple(own))
    if isinstance(arm,float) and p<=arm:
        return None,None,p,menu
    return op,ask,p,menu


def question_cost(e,visible,ask):
    if ask.service!=e.name[0]:
        return 0,len(ask.fields)
    return (sum(k in visible for k in ask.fields),
            sum(k not in e.required and k not in visible for k in ask.fields))


def score_prefix(e,arm,i):
    turns=e.turns[:i+1]
    history=[t[1] for t in turns]
    own=[Act.ask(e.name[0],a) for a,_,_ in turns[1:]]
    op,ask,_,_=decide(arm,history,own)
    shown=e.visible(i)
    missing=set(e.required)-shown.keys()
    if op:
        return check(tables,e,shown,op)[0]
    if not ask or ask.kind!=Kind.REQUEST:
        return 'stop'
    repeated,other=question_cost(e,shown,ask)
    if repeated or other:
        return 'repeated' if repeated else 'irrelevant'
    return 'ask' if set(ask.fields)<=missing else 'irrelevant'


def conversation(e,arm):
    messages,own=[e.turns[0][1]],[]
    visible=e.visible(0)
    track=[]
    for step in range(LIMIT+1):
        op,ask,p,menu=decide(arm,messages,own)
        row=dict(user=messages[-1],p=p,menu=menu,op=op,ask=ask,repeat=0,other=0,feedback='',source='')
        track.append(row)
        if op:
            verdict,read=check(tables,e,visible,op)
            if read and read.rows:
                row['source']=read.rows[0]
            break
        if not ask:
            verdict='stop'
            break
        if ask.kind!=Kind.REQUEST:
            verdict='blocked'
            break
        if step==LIMIT:
            verdict='budget'
            break
        row['repeat'],row['other']=question_cost(e,visible,ask)
        answer,supplied,row['feedback']=ctx.respond(e,ask)
        own.append(ask)
        messages.append(answer)
        visible.update(supplied)
    return dict(track=track,verdict=verdict)


@torch.inference_mode()
def run_one(e):
    prior={}
    auto={}
    for arm in arms:
        prior[arm]=[score_prefix(e,arm,i) for i in range(len(e.turns))]
        auto[arm]=conversation(e,arm)
    return e.uid,auto,prior


@torch.inference_mode()
def negative(uid):
    states={}
    for arm in arms:
        op,ask,_,_=decide(arm,[ctx.noise[uid]],[])
        states[arm]='call' if op else 'ask' if ask else 'stop'
    return uid,states


def load_model():
    path=WORK/'effects.npz'
    assert sha256(path.read_bytes()).hexdigest()==json.loads((HERE/'fit.json').read_text())['sha256']
    return Effects.load(path)


def evaluate(split):
    global tables,arms,model
    schema,tables,es,_=record(split)
    if split=='test':
        card=json.loads((HERE/'selection.json').read_text())
        assert card['weights']==json.loads((HERE/'fit.json').read_text())['sha256']
        arms=(OLD,BASIC,*dict.fromkeys([.50,card['threshold']]))
    else:
        arms=(OLD,BASIC,*CUTS)
    ctx.init(split,schema)
    model=load_model()
    start=perf_counter()
    with get_context('fork').Pool(12) as pool:
        output=[]
        for i,row in enumerate(pool.imap(run_one,es,chunksize=4),1):
            output.append(row)
            if i%400==0:
                print(split,i,round(perf_counter()-start,1),flush=True)
        noise=list(pool.map(negative,ctx.noise,chunksize=10))
    with (WORK/(split+'-dialogues.pkl')).open('wb') as f:
        pickle.dump((output,noise),f)
    print(split,len(es),len(noise),round(perf_counter()-start,1),flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('split',choices=('dev','test'))
    evaluate(cli.parse_args().split)
