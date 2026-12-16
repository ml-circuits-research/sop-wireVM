"""A contract projects the observed prefix onto alternative values and their source addresses."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class Alternative:
    value: object
    typed: tuple
    quotes: tuple
    features: tuple


def project(state, contract, inherited, bindings, scores, questions):
    """Keep typed witnesses and exact text addresses separate even when the value agrees."""
    roles = contract.required+contract.optional
    if not questions.keys()<=set(roles) or not inherited.keys()<=set(roles):
        raise ValueError('unknown role')
    typed = defaultdict(dict)
    for (links,features),score in zip(bindings,scores,strict=True):
        link = links[-1]
        if link.field not in roles or any(v.step>state.now for v in links):
            raise ValueError('invalid typed evidence')
        typed[link.field][link.value] = (tuple(links),features,float(score))
    literal = defaultdict(lambda:defaultdict(list))
    for k,(_,rows) in questions.items():
        for logp,step,start,end,value in rows:
            if not (0<=step<=state.now and 0<=start<end and end-start==len(value)):
                raise ValueError('invalid address')
            literal[k][value].append((logp,step,start,end))
    values = {k:tuple(dict.fromkeys((*typed[k],*literal[k]))) for k in roles}
    shared = Counter(v for k in roles for v in values[k])
    locked = Counter(inherited.values())
    grid = {}
    for k in roles:
        if k in inherited and inherited[k] not in typed[k]:
            raise ValueError('an inherited value needs a source')
        cells = []
        null,addrs = questions.get(k,(0.,[]))
        best = addrs[0][0] if addrs else 0.
        top = max((s for _,_,s in typed[k].values()),default=0.)
        common = (contract.transactional,k in contract.required,len(contract.required),
                  len(contract.optional),state.now,len(values[k]),len(typed[k]),len(literal[k]),
                  k in inherited, k in questions, null, best, top)
        for v in (None,*values[k]):
            links,stats,score = typed[k].get(v,((),(0.,)*24,0.))
            quotes = tuple(literal[k].get(v,()))
            feature = (v is None, k in inherited and inherited[k]==v,shared[v],locked[v],
                       len(v) if v else 0,bool(links),score,score-top if links else 0.,
                       bool(quotes),len(quotes))
            span = (0.,)*8
            if quotes:
                peak,step,start,end = quotes[0]
                logmass = peak+math.log(sum(math.exp(q[0]-peak) for q in quotes))
                span = (peak,peak-best,logmass,logmass-null,step%2,state.now-step,
                        min(state.now-q[1] for q in quotes),max(state.now-q[1] for q in quotes))
            cells.append(Alternative(v,links,quotes,(*common,*feature,*stats,*span)))
        grid[k] = tuple(cells)
    return grid


def decide(contract, grid, logits, fixed):
    """Use the empty value on a tie. Return partial decisions for evidence audits."""
    chosen = {}
    for k,cells in grid.items():
        if k in fixed:
            entry, = (a for a in cells if a.value==fixed[k])
        else:
            scores = np.asarray(logits[k])
            if scores.shape!=(len(cells),) or not np.isfinite(scores).all():
                raise ValueError('invalid comparison')
            winners = np.flatnonzero(scores==scores.max())
            entry = cells[int(winners[0])] if len(winners)==1 else cells[0]
        if entry.value is not None:
            if not entry.typed and not entry.quotes:
                raise ValueError('missing evidence')
            chosen[k] = entry
    return chosen, set(contract.required)<=chosen.keys()
