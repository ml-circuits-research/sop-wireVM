"""Estimate whether a local movement is supported, retaining holes and sources."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import prod

import numpy as np

from . import discourse as m
from .trajectory import select_bindings


def probabilities(scores):
    a = np.asarray(scores, np.float64)
    p = np.exp(a - a.max())
    return p/p.sum()


def sigmoid(score):
    return 1/(1+np.exp(-np.clip(score, -40, 40)))


@dataclass(frozen=True)
class Review:
    proposal: object
    identified: dict
    roles: tuple
    holes: tuple
    motion: float
    product: float
    confidence: tuple
    features: tuple
    evidence: tuple


def inspect(state, contract, movement, scores):
    """Describe each decision including optional omissions. Never fill a hole."""
    grouped = defaultdict(list)
    competing = defaultdict(set)
    for (links, _), score in zip(state.bindings(contract), scores, strict=True):
        key = links[-1].field
        grouped[key].append((score, links))
        competing[links[-1].value].add(key)
    roles = contract.required + contract.optional
    identified, holes, confidences, options = {}, [], [], []
    for key in roles:
        required = key in contract.required
        group = sorted(grouped[key], key=lambda p: -p[0])
        top, links = group[0] if group else (0., ())
        omit = not required and (not group or top < 0)
        tie = len(group)>1 and top == group[1][0]
        missing = not omit and (not group or tie)
        if missing:
            holes.append(key)
        elif not omit:
            identified[key] = links[-1]
        # Null represents a missing witness even if the field is compulsory.
        chances = probabilities([0., *(s for s, _ in group)])
        confidence = 0. if missing else float(chances[int(not omit)])
        confidences.append(confidence)
        options.append((key, group, links, missing, omit, confidence))
    proposal = select_bindings(state, contract, scores)
    assert (proposal is None) == bool(holes)
    if proposal:
        assert tuple(identified.values()) == proposal.bindings

    duplicate = Counter(l.value for l in identified.values())
    joint = Counter(l.step for l in identified.values())
    role_features = []
    for key, group, links, missing, omit, confidence in options:
        top = group[0][0] if group else 0.
        runner = group[1][0] if len(group) > 1 else 0.
        witness = links[-1] if links else None
        sources = {l.act for l in links}
        ages = [state.now-l.step for l in links]
        mentions = [l for l in links if l.span]
        xs = (key in contract.required, missing, omit, len(group), top, runner, top-runner,
              confidence, len(links), len(mentions), min(ages, default=-1), max(ages, default=-1),
              len(set(ages)), int(0 in ages), int(1 in ages),
              len(competing[witness.value]) if witness else 0,
              duplicate[witness.value] if witness else 0, joint[witness.step] if witness else 0,
              sum(l.service == contract.service for l in links),
              max((l.strength for l in mentions), default=0.),
              max((l.span[1]-l.span[0] for l in mentions), default=0),
              any(l.declared for l in mentions),
              *(s in sources for s in ('@call', '@result', '@user', '@system')))
        role_features.append(xs)
    width = 26
    matrix = np.asarray(role_features or [[0.]*width], dtype=np.float32)
    assert matrix.shape[1] == width
    decision = probabilities(movement)
    motion = float(decision.max())
    product = motion*prod(confidences)
    common = (motion, product, decision[0], decision[1], np.sort(decision)[-2],
              len(decision), contract.transactional, len(contract.required), len(contract.optional),
              len(holes), len(identified), len(joint), len(duplicate),
              state.now, len(state.last.literals), len(state.prev.literals),
              len(state.last.links), len(state.prev.links),
              *matrix.min(0), *matrix.max(0), *matrix.mean(0))
    return Review(proposal, identified, roles, tuple(holes), motion, product,
                  tuple(confidences), common, tuple(role_features))


def targets(review, contract, call):
    """Training and evaluation only. Never give a reference to the inspector."""
    if not call or call[0] != contract.name:
        return False, None
    got = {k:l.value for k,l in review.identified.items()}
    expected = call[1]
    mismatches = tuple(k for k in review.roles if k in review.holes or got.get(k) != expected.get(k))
    same = bool(review.proposal and got == expected)
    if set(expected) <= set(review.roles):
        assert same == (not mismatches)
    return same, mismatches


class EvidenceCheck:
    """Choose whether to retain a complete proposal, and rank roles for further evidence."""
    def __init__(self, weights):
        self.whole = m.Forest(weights, 'whole')
        self.gap = m.Forest(weights, 'gap')

    def batch(self, reviews):
        whole = sigmoid(self.whole([r.features for r in reviews]))
        gaps = sigmoid(self.gap([(*r.features, *slot) for r in reviews for slot in r.evidence]))
        out, offset = [], 0
        for r, prob in zip(reviews, whole, strict=True):
            end = offset+len(r.roles)
            out.append((float(prob) if r.proposal else 0., gaps[offset:end]))
            offset = end
        return out

    def decide(self, r):
        prob, gaps = self.batch([r])[0]
        return dict(probability=prob, accepted=r.proposal if prob >= .5 else None,
                    unresolved=r.holes, review=tuple(sorted(zip(r.roles, gaps), key=lambda x: -x[1])))


class ReviewedSession:
    """Return the selected movement and its evidence review, without executing anything."""

    def __init__(self, session, check):
        self.session = session
        self.check = check

    def reset(self):
        self.session.reset()

    def observe(self, user, *, previous=None):
        from .trajectory import vocabulary
        opts, scores = self.session.advance(user, previous=previous)
        if scores is None:
            return None
        move = int(np.argmax(scores))
        if move < 2:
            return move, None
        contract = opts[move-2]
        state = m.Position(self.session.history, vocabulary())
        weights = self.session.binder([f for _, f in state.bindings(contract)])
        r = inspect(state, contract, scores, weights)
        return move, dict(method=contract.name, evidence=r.identified, **self.check.decide(r))
