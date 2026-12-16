"""Frozen research policy and two controls. Precompute readings, never target arguments."""
from itertools import combinations
from multiprocessing import get_context
from pathlib import Path
import pickle

import torch
import replay_budget as b
from wirevm.tools.intervention import Act
from wirevm.tools.ask_required import first_read, required

from trial import prepare, run
from world import STORE, SERVICE
from variation import reply

ARMS = ('toolVSS','required','confirm')
READER = 'rvss-1494a483bc701735'
WEIGHT = Path('models/toolVSS/conditional-reads.npz')


def readings(cases, actor):
    reader = b.Readings('rvss')
    assert READER == reader.cache_key
    needed = set()
    for case in cases:
        needed.add(case.opening)
        fields = tuple(case.goal[3])
        for size in range(len(fields)+1):
            for subset in combinations(fields,size):
                act = Act.ask(SERVICE,subset or ('_',))
                needed.add(reply(act,case.goal,case.style)[0])
    def batch(texts):
        texts = sorted(texts)
        return dict(zip(texts,reader.read(texts,jobs=8),strict=True))
    initial = batch(needed)
    edits = {actor.names.apply(t,actor.names.edits(t,s,0)) for t,s in initial.items()}-needed
    initial.update(batch(edits))
    print('reader',len(initial),'empty',sum(not s for s in initial.values()),flush=True)
    return initial


def setup(cases,schema):
    global syntax
    torch.set_num_threads(1)
    b.r.names.setup('test')
    b.r.view = b.Interventions(schema,b.q.policy,3)
    assert b.q.sha(WEIGHT.read_bytes())==b.q.load(b.r.PARENT)['file']['sha256']
    syntax = {}
    b.r.actor = b.ConditionalReads.load(WEIGHT,b.q.policy,syntax.__getitem__)
    b.questioners = {12:b.load()[12]}
    b.PASSES = (12,)
    _,b.linked = b.models()
    b.adapt = {'change':b.p.models()['change']}
    syntax.update(readings(cases,b.r.actor))
    with (STORE/'readings.pkl').open('wb') as f:
        pickle.dump(syntax,f)


@torch.inference_mode()
def play(case):
    def messages(texts):
        return [(t,syntax[t]) for t in texts]
    def original(texts,own):
        return b.decisions(messages(texts),own)[12]
    def reference(explicit):
        def decide(texts,own):
            return required(b.r.view,top,messages(texts),own,explicit)
        return decide
    top = first_read(b.r.view,(case.opening,syntax[case.opening]))
    outcomes = [run(case,world,actor) for actor in (original,reference(False),reference(True))]
    return (case.key,top.name if top else None,dict(zip(ARMS,outcomes)))


if __name__=='__main__':
    world,cases,schema,checks = prepare()
    setup(cases,schema)
    with get_context('fork').Pool(8) as pool:
        results = list(pool.imap(play,cases,chunksize=4))
    with (STORE/'policies.pkl').open('wb') as f:
        pickle.dump(results,f)
    print('cases',len(results))
