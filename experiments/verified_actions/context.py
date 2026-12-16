"""Load only public toolVSS components at inference. Never pass an episode into a policy."""
from datetime import date, time
from itertools import combinations
import json
from pathlib import Path
import pickle
import sys

import numpy as np
import torch
import training_paths as folds
import replay_budget as b
from prepare_replies import openings
from outcomes import fetch
from episodes import record, WORK, HERE, SPLITS
from wirevm.reading import Readings
from wirevm.tools.shared_names import SharedNames

WEIGHT = Path('models/toolVSS/conditional-reads.npz')
READER = 'rvss-1494a483bc701735'
UNKNOWN = 'I have no preference.'


def controls(split):
    if split=='train':
        rows=openings()
        return {k:v[0] for k,v in list(rows.items())[:4096]}
    if split=='test':
        meta=b.q.load(HERE.parent/"e75_persona/sample.json")
        return {r["uid"]:r["text"] for r in fetch("persona-sample",meta["sha"])}
    return {}


def short(value):
    if len(value) not in (5,10) or (len(value)==5 and value[2]!=":"):
        return value
    try:
        return date.fromisoformat(value).strftime('%B %-d')
    except ValueError:
        try:
            return time.fromisoformat(value).strftime('%-I:%M %p')
        except ValueError:
            return value


def brief(visible):
    return ', '.join(short(v) for v in visible.values())+'.' if visible else UNKNOWN


def respond(e,question):
    fields=question.fields
    exact=e.reply(question.service,fields)
    if exact:
        return (*exact,'archive')
    known=e.visible(len(e.turns)-1) if question.service==e.name[0] else {}
    sent={k:known[k] for k in fields if k in known}
    return brief(sent),sent,'short' if sent else 'unknown'


def prepare(split):
    _,_,es,_=record(split)
    reader=Readings('rvss')
    assert reader.cache_key==READER
    noise=controls(split)
    needed={msg for e in es for _,msg,_ in e.turns}|set(noise.values())|{UNKNOWN}
    if split!='train':
        for e in es:
            known=e.visible(len(e.turns)-1)
            for n in range(1,4):
                for keys in combinations(sorted(known),n):
                    needed.add(brief({k:known[k] for k in keys}))
    def batch(texts):
        ordered=sorted(texts)
        return dict(zip(ordered,reader.read(ordered,jobs=8),strict=True))
    mapping=batch(needed)
    with np.load(WEIGHT,allow_pickle=False) as z:
        names=SharedNames.load(z['names'].tobytes())
    edits={names.apply(t,names.edits(t,s,0)) for t,s in mapping.items()}-needed
    mapping.update(batch(edits))
    print(split,len(needed),len(edits),'new',reader.fresh,flush=True)
    with (WORK/(split+'-sop.pkl')).open('wb') as f:
        pickle.dump((mapping,noise),f)


def init(split,schema):
    global actors,syntax,noise,policies
    torch.set_num_threads(1)
    with (WORK/(split+'-sop.pkl')).open('rb') as f:
        syntax,noise=pickle.load(f)
    q=b.q
    assert q.sha(WEIGHT.read_bytes())==q.load(b.r.PARENT)['file']['sha256']
    if split=='train':
        origin=date.fromisoformat(q.load(q.f.PREV/'table.json')['origin'])
        policies=[folds.build(schema,i,origin)[0] for i in range(2)]
    else:
        q.setup(split)
        policies=[q.policy]
        b.r.view=b.Interventions(schema,q.policy,3)
        b.questioners={12:b.load()[12]}
        b.PASSES=(12,)
        b.adapt={'change':b.p.models()['change']}
    actors=[b.ConditionalReads.load(WEIGHT,p,syntax.__getitem__) for p in policies]
    b.r.actor=actors[0]
    _,b.linked=b.models()


def actor(uid):
    return actors[folds.side(uid) if len(actors)>1 else 0]


if __name__=='__main__':
    for split in sys.argv[1:] or SPLITS:
        prepare(split)
