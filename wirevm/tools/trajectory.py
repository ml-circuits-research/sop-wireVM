"""Causal text views of a local operation frame. No external actions are executed."""
from collections import defaultdict
from dataclasses import replace
from functools import lru_cache

import numpy as np

from . import discourse
from .destinations import WIDTH, compatible, resolve, sketch, terms
from .effects import revealed


def point(sop):
    return sketch(*terms(sop), bound=True)


def coordinates(catalog):
    by_service = defaultdict(list)
    for c in discourse.contracts(catalog):
        by_service[c.service].append(c)
    return {s: tuple(sorted(cs, key=lambda c: c.name)) for s, cs in by_service.items()}


@lru_cache(maxsize=128)
def menu_points(methods):
    """Public semantics of an operation and its argument roles, shared across contexts."""
    result = np.zeros((2+len(methods), 2*WIDTH), np.float32)
    for i, c in enumerate(methods, 2):
        words = sorted(c.description | discourse.words(c.method))
        roles = [(tag, w) for tag, keys in [('required', c.required), ('optional', c.optional)]
                 for k in keys for w in sorted(discourse.words(k))]
        result[i] = sketch(words, roles, bound=True)
    return result


def local_frame(methods, previous):
    """Describe action options relative to the previous call, without positional IDs."""
    old, = [c for c in methods if c.name == previous]
    prior = set(old.required + old.optional)
    common = [old.transactional, len(old.required), len(old.optional), len(methods)]
    # The first two options represent staying put and leaving the local frame.
    rows = [[1, 0, *common, *([0]*7)], [0, 1, *common, *([0]*7)]]
    for c in methods:
        now = set(c.required + c.optional)
        rows.append([0, 0, *common, c == old, c.transactional, len(c.required), len(c.optional),
                     len(prior.intersection(c.required)), len(prior.intersection(c.optional)),
                     len(prior - now)])
    return np.arcsinh(np.array(rows, dtype=np.float32))


def vocabulary():
    # The only source tags here are speaker and actual machine observations.
    return dict(acts=('@user', '@system', '@result'), shapes=(), tags=())


def event(step, utterance, sop, lexicon, speaker, call=None, codec=None):
    """One observed utterance, possibly accompanied by its own recorded machine step."""
    base = discourse.user(step, utterance, sop, lexicon)
    tag = {'USER': '@user', 'SYSTEM': '@system'}[speaker]
    links = tuple(replace(l, act=tag) for l in base.links)
    if codec is not None:
        links += codec.links(step, utterance, sop, tag)
    if not call:
        return replace(base, links=links)
    if speaker != 'SYSTEM':
        raise ValueError('a user message cannot supply an operation')
    name, args, rows = call
    extra = [discourse.Link(step, name[0], '@call', k, v) for k, v in sorted(args.items())]
    # A result with multiple alternatives never grants a link to an arbitrary row.
    axes = sorted({k for row in rows for k in row})
    visible = revealed(rows, axes, utterance) if sop else ()
    stable = resolve(compatible(rows, visible, axes), axes)
    extra.extend(discourse.Link(step, name[0], '@result', k, v) for k, v in stable.items())
    return replace(base, links=links+tuple(extra), calls=(name,),
                   marks=tuple((l.service, l.act, l.field) for l in extra))


def select_bindings(state, contract, scores):
    """Return a witnessed proposal or stop if a selected role is tied or unavailable."""
    if not all(k in state.links for k in contract.required):
        return None
    grouped = defaultdict(list)
    for (links, _), value in zip(state.bindings(contract), scores, strict=True):
        grouped[links[-1].field].append((value, links[-1]))
    links = []
    for field in contract.required + contract.optional:
        group = grouped[field]
        best = max((s for s, _ in group), default=-np.inf)
        if field in contract.optional and best < 0:
            continue
        winners = [link for s, link in group if s == best]
        if len(winners) != 1:
            return None
        links.append(winners[0])
    return discourse.Proposal(contract.name, tuple(links))


class Trajectory:
    """Single-step NumPy inference for the compact VSA projection."""

    def __init__(self, params):
        self.w = {k: np.asarray(v, np.float32) for k, v in params.items()}
        self.reset()

    def reset(self):
        self.state = np.zeros(self.w['memory.weight_hh_l0'].shape[1], np.float32)

    def dense(self, x, name):
        return x @ self.w[name+'.weight'].T + self.w[name+'.bias']

    def encode(self, points):
        x = self.dense(points, 'encode.0')
        centered = x - x.mean(axis=-1, keepdims=True)
        values = centered/np.sqrt(np.mean(centered**2, axis=-1, keepdims=True) + 1.e-5)
        return np.tanh(values*self.w['encode.1.weight'] + self.w['encode.1.bias'])

    def advance(self, before, user, methods, previous):
        """Consume system(t-1), user(t). Before the first call update memory only."""
        a, b = self.encode(np.stack([point(before), point(user)]))
        pair = np.concatenate((a, b))
        h = self.state
        x = pair @ self.w['memory.weight_ih_l0'].T + self.w['memory.bias_ih_l0']
        y = h @ self.w['memory.weight_hh_l0'].T + self.w['memory.bias_hh_l0']
        r, z, _ = np.split(1/(1+np.exp(-(x+y))), 3)
        self.state = z*h + (1-z)*np.tanh(np.split(x, 3)[2] + r*np.split(y, 3)[2])
        if previous is None:
            return None
        options = local_frame(methods, previous)
        evidence = np.concatenate((pair, h))
        desc = self.encode(menu_points(methods))
        features = np.column_stack((np.broadcast_to(evidence, (len(options), len(evidence))),
                                    options, desc, desc*a, desc*b))
        logits = self.dense(np.tanh(self.dense(features, 'score.0')), 'score.2').ravel()
        return logits


class Session:
    """Walk an observed dialogue in speaker order. A proposal has no execution rights.

    An input is always one current user utterance. Only the *previous* system
    reply and operation are observed. The outer caller owns the reader and
    must provide the correct pair of readings. There is no next-reply input.
    """

    def __init__(self, catalog, selector, binder, lexicon, codec=None):
        self.methods = coordinates(catalog)
        self.selector = selector
        self.binder = binder
        self.lexicon = lexicon
        self.codec = codec
        self.reset()

    def reset(self):
        self.selector.reset()
        self.history = []
        self.anchor = None

    def advance(self, user, *, previous=None):
        """Consume one observation and expose local options without committing a binding."""
        if bool(self.history) != (previous is not None):
            raise ValueError('one prior reply is required after the first turn')
        previous_sop = None
        if previous is not None:
            before, previous_sop, call = previous
            if call:
                name = call[0]
                if name not in {c.name for c in self.methods.get(name[0], ())}:
                    raise ValueError('unknown observed method')
                self.anchor = name
            self.history.append(event(len(self.history), before, previous_sop,
                                      self.lexicon, 'SYSTEM', call, self.codec))
        message, reading = user
        self.history.append(event(len(self.history), message, reading, self.lexicon,
                                  'USER', codec=self.codec))
        opts = self.methods[self.anchor[0]] if self.anchor else ()
        return opts, self.selector.advance(previous_sop, reading, opts, self.anchor)

    def observe(self, user, *, previous=None):
        opts, scores = self.advance(user, previous=previous)
        if scores is None:
            return None
        move = int(np.argmax(scores))
        chosen = None
        if move >= 2:
            state = discourse.Position(self.history, vocabulary())
            contract = opts[move-2]
            if all(k in state.links for k in contract.required):
                weights = self.binder([f for _, f in state.bindings(contract)])
                chosen = select_bindings(state, contract, weights)
        return move, chosen
