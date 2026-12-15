"""One-hop, learned changes of coordinates over a frozen dialogue position.

Scores attach existing evidence to a target role. Original witnesses remain
immutable. Derived witnesses are local to the destination service.
"""
from collections import defaultdict
from copy import copy
from dataclasses import dataclass
from functools import lru_cache

from . import discourse as m


@dataclass(frozen=True, kw_only=True)
class Mapped(m.Link):
    origin: m.Link
    destination: str

    @classmethod
    def via(cls, link, service, field):
        if link.field == field or isinstance(link, Mapped):
            raise ValueError('need an original witness on a different axis')
        return cls(link.step, link.service, link.act, field, link.value, link.span,
                   link.strength, link.declared, link.syntax, origin=link, destination=service)


class Atlas:
    """Each axis is described by public contract data, without term lists."""
    def __init__(self, catalog):
        self.fields = {}
        self.names = {}
        self.descriptions = {}
        self.enumerations = {}
        by_key = defaultdict(list)
        for service in catalog:
            name = service['service_name']
            needed = set()
            for call in service['intents']:
                needed.update(call['required_slots'])
                needed.update(call['optional_slots'])
            self.fields[name] = tuple(sorted(needed))
            for item in service['slots']:
                key = item['name']
                by_key[key].append(name)
                self.names[key] = m.words(key)
                self.descriptions[name, key] = frozenset(m.surface(item['description']))
                self.enumerations[name, key] = frozenset(item['possible_values'])
        # Surface evidence has a role but no known source service.
        for key, services in by_key.items():
            for table in (self.descriptions, self.enumerations):
                table['', key] = frozenset().union(*(table[s, key] for s in services))

    @lru_cache(maxsize=100000)
    def relation(self, service, target, source_service, source):
        t, s = (service, target), (source_service, source)
        tn, sn = self.names[target], self.names.get(source, m.words(source))
        td, sd = self.descriptions[t], self.descriptions.get(s, frozenset())
        te, se = self.enumerations[t], self.enumerations.get(s, frozenset())
        def overlap(a, b):
            shared = len(a & b)
            return shared, shared/max(len(a), 1), shared/max(len(b), 1)
        return (*overlap(tn, sn), *overlap(td, sd), *overlap(te, se),
                len(tn & sd), len(sn & td), bool(te), bool(se))


def relative(state, service, links):
    """Only value equality groups sources. There are no value ID features."""
    now = state.now
    last = links[-1]
    spans = [l for l in links if l.span]
    local = [l.step for l in links if l.service == service]
    acts = {l.act for l in links}
    tags = {key for l in spans for key in l.syntax}
    return (len(links), len(spans), len(local), len({l.field for l in links}),
            now-links[0].step, now-last.step, now-local[-1] if local else -1,
            now-spans[-1].step if spans else -1,
            max((l.strength for l in spans), default=0.),
            max((l.span[1]-l.span[0] for l in spans), default=0),
            any(l.declared for l in spans),
            *m.incidence(state.vocab['acts']+('@call',), acts),
            *m.incidence(state.vocab['tags'], tags))


def candidates(state, atlas, *, training=False):
    """During fitting hide the direct source for this target-value pair.

    At inference a direct binding is left alone. No prediction can invent a
    new value or activate a frame from the as-yet-unobserved next response.
    """
    active = sorted({s for s, _, _ in state.prev.marks} | {s for s, _ in state.prev.calls})
    if not active:
        return
    sources = defaultdict(list)
    for values in state.links.values():
        for value, links in values.items():
            sources[value].extend(links)
    message = state.last.literals
    for service in active:
        by_value = {}
        for value, links in sources.items():
            ordered = tuple(sorted(links, key=lambda l: l.step))
            by_value[value] = ordered, relative(state, service, ordered)
        for target in atlas.fields[service]:
            direct = state.links.get(target, {})
            marks = {a for s, a, k in state.recent if s == service and k == target}
            common = (state.now, len(message), len(state.prev.calls),
                      state.now-state.fields.get((service, target), -100), len(marks),
                      *m.incidence(state.vocab['acts'], marks),
                      *m.incidence(state.vocab['acts'], state.acts))
            tn, td = atlas.names[target], atlas.descriptions[service, target]
            current = (len(tn & message), len(td & message))
            for value, (links, base) in by_value.items():
                if value in direct:
                    if not training:
                        continue
                    links = tuple(l for l in links if l.field != target)
                    if not links:
                        continue
                    base = relative(state, service, links)
                related = [atlas.relation(service, target, l.service, l.field) for l in links]
                best = related[0] if len(related) == 1 else tuple(map(max, zip(*related)))
                desc = (*current, *best, *related[-1],
                        max(len(m.words(l.field) & message) for l in links))
                yield service, target, links, (*common, len(direct)-int(value in direct), *base), desc


class Projected:
    """Add secondary coordinates without affecting other service menus."""
    def __init__(self, original, additions):
        self.original = original
        self.frames = {}
        for service, field, links in additions:
            if service not in self.frames:
                local = copy(original)
                local.links = dict(original.links)
                self.frames[service] = local
            local = self.frames[service]
            if not links or any(l not in original.links.get(l.field, {}).get(l.value, ())
                                for l in links):
                raise ValueError('source absent from the original prefix')
            value = links[0].value
            if any(l.value != value for l in links):
                raise ValueError('conflicting value identities')
            if field not in local.links or local.links[field] is original.links.get(field):
                local.links[field] = dict(original.links.get(field, {}))
            if value in local.links[field]:
                raise ValueError('a direct or alternative binding already exists')
            local.links[field][value] = [Mapped.via(l, service, field) for l in links]

    def position(self, contract):
        return self.frames.get(contract.service, self.original)

    def possible(self, contract, args):
        return self.position(contract).possible(contract, args)

    def supported(self, schema):
        for c in schema:
            yield from self.position(c).supported((c,))

    def features(self, c):
        return self.position(c).features(c)

    def bindings(self, c):
        return self.position(c).bindings(c)


def project(states, atlas, models):
    """Batch both transfer conditions over exactly the same potential edges."""
    rows, edges = [], []
    for i, state in enumerate(states):
        for service, target, links, base, desc in candidates(state, atlas):
            edges.append((i, service, target, links))
            rows.append(base+desc)
    results = []
    for model in models:
        # The control was fit on just the leading columns. Its trees cannot
        # select any column from the appended descriptor features.
        scores = model(rows)
        additions = [[] for _ in states]
        for score, (i, service, target, links) in zip(scores, edges, strict=True):
            if score >= 0:
                additions[i].append((service, target, links))
        results.append([Projected(s, extra) for s, extra in zip(states, additions, strict=True)])
    return results
