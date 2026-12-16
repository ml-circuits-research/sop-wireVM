"""Inspect nominated options after freezing decisions. Never feed a label to an actor."""
from collections import Counter
from multiprocessing import get_context
import pickle

from actors import setup, b, torch
import actors
from trial import prepare
from variation import tokens
from client import visible,spoken
from world import STORE
from wirevm.tools.destinations import terms
from wirevm.tools.discourse import surface
from wirevm.tools.conditional_action import alternatives


@torch.inference_mode()
def inspect_opening(case):
    sop = actors.syntax[case.opening]
    goal = case.goal
    observed = visible(goal,case.level)
    full = tokens(goal) if case.style=='varied' else {k:spoken(v) for k,v in observed.items()}
    words = Counter(terms(sop)[0])
    missing = [k for k in observed if Counter(surface(full[k]))-words]
    history = [(case.opening,sop,None)]
    _,spaces = b.menus(b.r.actor,history)
    pairs,_ = alternatives(spaces,b.r.actor.revision,b.r.actor.boundary)
    names = [s.original.projection.contract.name for s in spaces]
    named = goal[2] in names
    rank = names.index(goal[2]) + 1 if named else 0
    absent = []
    selected = ready = False
    conflict = []
    proposed = []
    if named:
        pair = pairs[rank-1]
        for d in (pair.original,pair.revised):
            proposed.append(d.values)
            if case.level!='complete' or not observed.items() <= d.values.items():
                continue
            defaults = world.spec[goal[2]]['optional_slots']
            extra = [(k,v) for k,v in d.values.items() if k not in observed and v!=defaults.get(k)]
            conflict.extend(extra)
            if d.complete and not extra:
                ready = True
        space = spaces[rank-1]
        values = {a.key:a.values for a in space.axes}
        absent = [k for k,v in observed.items() if v not in values[k]]
        selected = any(observed.items() <= d.values.items() for d in (pair.original,pair.revised))
    return dict(key=case.key,empty=not sop,missing=missing,rank=rank,absent=absent,selected=selected, ready=ready, conflict=conflict, proposed=proposed)


if __name__=='__main__':
    assert (STORE/'policies.pkl').exists()
    world,cases,schema,_ = prepare()
    setup(cases,schema)
    with get_context('fork').Pool(6) as pool:
        details = pool.map(inspect_opening,cases,chunksize=6)
    with (STORE/'openings.pkl').open('wb') as f:
        pickle.dump(details,f)
