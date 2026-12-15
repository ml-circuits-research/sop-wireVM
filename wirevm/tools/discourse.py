"""Projection onto observable operation contracts, without executing a command.

Each candidate role points to one or more possible values, each backed by one
or more earlier events. The scorer sees relations between these events, never
the opaque ID assigned to an argument after grounding. A proposal is NOT permission to call a service.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache
import re
import numpy as np

from ..sop import parse
from .dialogue_space import pieces, aligned


@lru_cache(16384)
def words(name):
    return frozenset(pieces(re.sub(r'([a-z])([A-Z])', r'\1 \2', name.replace('_', ' '))))


@dataclass(frozen=True)
class Contract:
    service: str
    method: str
    required: tuple
    optional: tuple
    transactional: bool
    description: frozenset

    @property
    def name(self):
        return self.service, self.method


@dataclass(frozen=True)
class Link:
    step: int
    service: str
    act: str
    field: str
    value: object
    span: tuple = ()
    strength: float = 1.
    declared: bool = False
    syntax: tuple = ()


@dataclass(frozen=True)
class Event:
    step: int
    links: tuple
    marks: tuple = ()     # service, action, field
    calls: tuple = ()
    literals: frozenset = frozenset()
    shapes: tuple = ()


@lru_cache(30000)
def surface(text):
    return tuple(pieces(text))


def user(step, text, sop, lexicon):
    """Use text for offsets. A span must be present in a valid reading."""
    if not sop:
        return Event(step, ())
    wires = parse(sop)
    tokens = surface(text)
    counts = Counter(t for w in wires for _, value in w.strings() for t in pieces(value))
    assignments = aligned(tokens, wires)
    tags = {i: (w.type, key) for w in wires for i, key in assignments.get(w.id, ())}
    forms = [(w.type, w.get('form', '')) for w in wires]
    forms.extend((w.type, key, value.casefold()) for w in wires for key, value in w.strings())
    links = []
    for i, tok in enumerate(tokens):
        node = lexicon
        seen = Counter()
        for j in range(i, len(tokens)):
            v = tokens[j]
            node = node.get(v)
            if node is None:
                break
            seen[v] += 1
            if seen[v] > counts[v]:
                break
            for field, value, strength, declared in node.get(None, ()):
                links.append(Link(step, '', '', field, value, (i, j+1), strength, declared,
                                  tuple(tags[k] for k in range(i, j+1) if k in tags)))
    return Event(step, tuple(links), literals=frozenset(counts), shapes=tuple(forms))


def observation(step, frames):
    """Project only the previous operation's own arguments and emitted actions."""
    links, marks, calls = [], [], []
    for f in frames:
        service = f['service']
        call = f.get('service_call')
        if call:
            calls.append((service, call['method']))
            for field, value in call['parameters'].items():
                links.append(Link(step, service, '@call', field, value))
        for a in f['actions']:
            key = a['slot']
            marks.append((service, a['act'], key))
            if key:
                links.extend(Link(step, service, a['act'], key, value)
                             for value in a['canonical_values'])
    return Event(step, tuple(links), tuple(marks), tuple(calls))


def renamed(events, mapping):
    return [replace(e, links=tuple(replace(l, value=mapping[l.value]) for l in e.links))
            for e in events]


def incidence(vocab, observed):
    return tuple(int(x in observed) for x in vocab)


class Position:
    """A prefix projected onto candidate role bindings, with exact source pointers."""
    def __init__(self, events, vocab):
        self.last = events[-1]
        self.now = self.last.step
        self.prev = events[-2] if len(events) >= 2 else Event(-1, ())
        self.links = defaultdict(lambda: defaultdict(list))
        self.services = {}
        self.fields = {}
        self.methods = {}
        self.vocab = vocab
        self.past = set()
        for event in events:
            if event is not self.last:
                self.past.update(event.literals)
            for service, _, field in event.marks:
                self.services[service] = event.step
                self.fields[service, field] = event.step
            for method in event.calls:
                self.methods[method] = event.step
            for l in event.links:
                self.links[l.field][l.value].append(l)
        self.recent = set(self.prev.marks)
        self.acts = {a for _, a, _ in self.recent}
        self.common = (self.now, len(self.last.literals), len(self.prev.calls),
                       len(self.prev.marks), len(self.last.links),
                       *incidence(vocab['acts'], self.acts),
                       *incidence(vocab['shapes'], set(self.last.shapes)))

    def supported(self, schema):
        for contract in schema:
            if all(k in self.links for k in contract.required):
                yield contract

    def possible(self, contract, args):
        keys = set(args)
        return (set(contract.required) <= keys <= set(contract.required + contract.optional)
                and all(v in self.links.get(k, {}) for k, v in args.items()))

    def features(self, c):
        previous = [(a, k) for s, a, k in self.recent if s == c.service]
        active = {k for _, k in previous}
        required = set(c.required)
        optional = set(c.optional)
        features = [*self.common, c.transactional, len(required), len(optional),
                    self.now-self.services.get(c.service, -100),
                    self.now-self.methods.get(c.name, -100), len(previous),
                    len(active & required), len(active & optional), len(active-required-optional),
                    *incidence(self.vocab['acts'], {a for a, _ in previous})]
        for bag in (words(c.method), words(c.service), c.description):
            features.extend([len(bag & self.last.literals), len(bag & self.past)])
        for group in (c.required, c.optional):
            n = now = last = local = many = old = 0
            for field in group:
                choices = self.links.get(field, {})
                n += bool(choices)
                many += len(choices) > 1
                local += (c.service, field) in self.fields
                age = min((self.now-ls[-1].step for ls in choices.values()), default=-1)
                now += age == 0
                last += age == 1
                old += age > 1
            features.extend([n, now, last, local, many, old])
        return features

    def bindings(self, c):
        """Yield unique value choices with features and all supporting links."""
        for key in c.required+c.optional:
            options = self.links.get(key)
            if not options:
                continue
            acts = {a for s, a, k in self.recent if s == c.service and k == key}
            base = [c.transactional, key in c.required, len(options), len(acts),
                    len(words(key) & self.last.literals), self.now-self.fields.get((c.service, key), -100),
                    *incidence(self.vocab['acts'], acts)]
            newest = max(ls[-1].step for ls in options.values())
            for links in options.values():
                end = links[-1]
                mentions = [l for l in links if l.span]
                sources = {l.act for l in links}
                local = [l for l in links if l.service == c.service]
                syntax = {t for l in mentions for t in l.syntax}
                yield links, [*base, len(links), len(mentions), len(local),
                              self.now-end.step, self.now-links[0].step, newest-end.step,
                              self.now-local[-1].step if local else -1,
                              self.now-mentions[-1].step if mentions else -1,
                              max((l.strength for l in mentions), default=0.),
                              max((l.span[1]-l.span[0] for l in mentions), default=0),
                              any(l.declared for l in mentions),
                              *incidence(self.vocab['acts']+('@call',), sources),
                              *incidence(self.vocab['tags'], syntax)]


@dataclass(frozen=True)
class Proposal:
    name: tuple
    bindings: tuple

    @property
    def signature(self):
        return self.name, frozenset((link.field, link.value) for link in self.bindings)


def resolve(position, contract, scores, latest=False):
    """Typed proposal. Ties follow evidence order, independent of value identity."""
    by_key = defaultdict(list)
    for (links, _), score in zip(position.bindings(contract), scores, strict=True):
        by_key[links[-1].field].append((score, links[-1]))
    chosen = []
    for key in contract.required + contract.optional:
        choices = by_key[key]
        if not choices:
            if key in contract.required:
                raise ValueError('unsupported required coordinate')
            continue
        score, link = max(choices, key=lambda pair: pair[0])
        if key in contract.required or score >= 0:
            if latest:
                link = max(choices, key=lambda pair: pair[1].step)[1]
            chosen.append(link)
    return Proposal(contract.name, tuple(chosen))


class Forest:
    """Minimal inference for an exported additive tree scorer (log odds)."""
    def __init__(self, archive, name):
        self.base, self.feature, self.threshold, self.left, self.right, self.value = (
            archive[name+'_'+k] for k in ('base', 'feature', 'threshold', 'left', 'right', 'value'))

    def __call__(self, rows):
        if not len(rows):
            return np.empty(0)
        x = np.asarray(rows, dtype=np.float32)
        output = np.full(len(x), self.base, dtype=np.float64)
        indexes = np.arange(len(x))
        for f, t, l, r, v in zip(self.feature, self.threshold, self.left, self.right, self.value):
            node = np.zeros(len(x), dtype=np.int32)
            while np.any(l[node] != node):
                node = np.where(x[indexes, f[node]] <= t[node], l[node], r[node])
            output += v[node]
        return output


def propose(position, schema, select, bind):
    options = list(position.supported(schema))
    if not options:
        return None
    scores = select([position.features(c) for c in options])
    i = int(np.argmax(scores))
    if scores[i] < 0:
        return None
    selected = options[i]
    return resolve(position, selected, bind([f for _, f in position.bindings(selected)]))


def fields(schema):
    return {slot['name'] for s in schema for slot in s['slots']}


def make_lexicon(schema, aliases):
    allowed = fields(schema)
    totals = Counter()
    declared = {(surface(value), item['name'], value)
                for s in schema for item in s['slots'] for value in item['possible_values']
                if surface(value)}
    for (span, field, value), count in aliases.items():
        if field in allowed:
            totals[span] += count
    trie = {}
    for span, field, value in sorted(aliases.keys() | declared):
        if field not in allowed:
            continue
        node = trie
        for tok in span:
            node = node.setdefault(tok, {})
        key = span, field, value
        node.setdefault(None, []).append((field, value, aliases.get(key, 0)/max(1, totals[span]), key in declared))
    return trie


def contracts(schema):
    return tuple(Contract(s['service_name'], c['name'], tuple(c['required_slots']),
                            tuple(c['optional_slots']), c['is_transactional'],
                            frozenset(surface(c['description'])))
                 for s in schema for c in s['intents'])


def configuration(meta, catalog):
    vocab = {k: tuple(tuple(x) if isinstance(x, list) else x for x in v)
             for k, v in meta['vocab'].items()}
    aliases = Counter({(tuple(span), field, value): n
                       for span, field, value, n in meta['aliases']})
    return vocab, make_lexicon(catalog, aliases), contracts(catalog)


def choose(states, schema, scorers):
    """Batch the same two scoring operations as discourse.propose."""
    select, bind = scorers
    menus = [list(state.supported(schema)) for state in states]
    scores = select([state.features(c) for state, menu in zip(states, menus) for c in menu])
    chosen, start = [], 0
    for menu in menus:
        part = scores[start:start+len(menu)]
        chosen.append(menu[np.argmax(part)] if len(part) and max(part) >= 0 else None)
        start += len(part)
    options = [[f for _, f in state.bindings(c)] if c else []
               for state, c in zip(states, chosen)]
    scores = bind([row for opts in options for row in opts])
    start = 0
    out = []
    for state, c, part in zip(states, chosen, options):
        if c is None:
            out.append((None, None))
        else:
            section = scores[start:start+len(part)]
            out.append((resolve(state, c, section), resolve(state, c, section, True)))
            start += len(part)
    assert start == len(scores)
    return out
