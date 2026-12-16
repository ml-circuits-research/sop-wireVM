"""Rank complete assignments to a selected operation. No scorer receives the logged call."""
from dataclasses import dataclass
from itertools import combinations
from collections import Counter

import numpy as np

from . import discourse as m
from .obligations import sigmoid


@dataclass(frozen=True)
class Candidate:
    method: tuple
    inherited: dict
    additions: dict
    features: tuple

    @property
    def arguments(self):
        return {**{k:v.value for k,v in self.inherited.items()},
                **{k:v[-1] for k,v in self.additions.items()}}


def summary(rows):
    if not rows:
        return (0.,)*3
    return (min(rows),max(rows),sum(rows)/len(rows))


def features(contract, review, choices, additions, now):
    """Symmetric summaries over roles. Identity comparisons only use the observed prefix."""
    inherited = {k:v.value for k,v in review.identified.items()}
    assigned = {**inherited, **{k:v[-1] for k,v in additions.items()}}
    duplicates = Counter(assigned.values())
    signals = [len(assigned),len(assigned)-len(duplicates),len(additions),len(choices)]
    links = Counter((v[0],v[1],v[2]) for v in additions.values())
    signals.append(len(links))
    agreement = Counter()
    for k,(span,_) in choices.items():
        if span and k in inherited:
            agreement[span[-1]==inherited[k]]+=1
    signals += [agreement[True], agreement[False]]
    for required in (True,False):
        for chosen in (True,False):
            indexes = [k for k in choices if (k in contract.required)==required
                       and k not in inherited and (k in additions)==chosen]
            spans = [choices[k][0] for k in indexes if choices[k][0]]
            signals += [len(indexes), len(spans)]
            for j in range(3):
                signals += summary([choices[k][1][j] for k in indexes])
            for values in ([now-v[0] for v in spans], [v[2]-v[1] for v in spans],
                           [v[0]%2 for v in spans], [duplicates[v[3]] for v in spans],
                           [links[tuple(v[:3])] for v in spans]):
                signals += summary(values)
    return (*review.features,*signals)


def variants(c,review,choices,now):
    """A compulsory hole may be filled only by an actual quote. Keep optional omission."""
    available = {k:span for k,(span,_) in choices.items() if span and k not in review.identified}
    if not available.keys() <= set(review.roles):
        raise ValueError('quote for an unrelated field')
    if any(not (0<=step<=now and 0<=start<end and end-start==len(value))
           for step,start,end,value in available.values()):
        raise ValueError('invalid source address')
    if not set(review.holes) <= available.keys():
        return
    optional = sorted(available.keys()-set(review.holes))
    if not set(optional) <= set(c.optional):
        raise ValueError('a required argument was not identified as a hole')
    for size in range(len(optional)+1):
        for picked in combinations(optional,size):
            additions = {k:available[k] for k in (*review.holes,*picked)}
            yield Candidate(c.name,review.identified,additions,
                            features(c,review,choices,additions,now))


def best(candidates,probabilities):
    """Never resolve equally supported, equally small competing assignments by name."""
    entries = list(zip(candidates,probabilities,strict=True))
    if not entries:
        return None,0.
    maximum = max((p,-len(c.additions)) for c,p in entries)
    final = [(c,float(p)) for c,p in entries if (p,-len(c.additions))==maximum]
    return final[0] if len(final)==1 else (None,0.)


class Choice:
    def __init__(self, weights):
        self.scorer = m.Forest(weights,'choice')

    def score(self, candidates):
        return sigmoid(self.scorer([c.features for c in candidates]))

    def decide(self, candidates):
        options = list(candidates)
        chosen,prob = best(options,self.score(options))
        return chosen if prob>=.5 else None
