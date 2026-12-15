"""Infer coordinates from observed answers to earlier questions.

An address is a local handle, never a model feature. Only aggregates of
question terms and visible effects survive calibration. No response text or
returned values are stored in this index.
"""
from collections import Counter, defaultdict
from math import sqrt

import numpy as np

from .destinations import compatible, resolve, terms
from .dialogue_space import pieces


def tokens(sop):
    literals, roles = terms(sop)
    return (frozenset(literals), frozenset(roles))


def match_effects(row, reply, visible):
    """Competing and overlapping surface spans cannot uniquely identify a field."""
    words = pieces(reply)
    spans = defaultdict(set)
    for key, value in row.items():
        part = pieces(value)
        if not part:
            continue
        for i in range(len(words)-len(part)+1):
            if words[i:i+len(part)] == part:
                spans[i, i+len(part)].add(key)
    certain, uncertain = set(), set()
    for (a, b), keys in spans.items():
        if len(keys) == 1 and all((a, b) == (x, y) or y <= a or b <= x for x, y in spans):
            certain.update(keys)
        else:
            uncertain.update(keys)
    return certain-visible, uncertain-certain-visible, (certain | uncertain) & visible


class Counts:
    def __init__(self):
        self.size = 0
        self.bags = Counter(), Counter()

    def add(self, query):
        self.size += 1
        for counts, features in zip(self.bags, query, strict=True):
            counts.update(features)


def association(all_seen, hits, words, total, positives):
    # Only symmetric reductions over the features of the current question.
    if not positives or not words:
        return (0.,)*7
    best = rate = top = other = mass = precision = coverage = 0.
    for w in words:
        n = hits.get(w, 0)
        if not n:
            continue
        df = all_seen[w]
        p = n/df
        score = (n - df*positives/total)/sqrt(df)
        best = max(best, n)
        rate = max(rate, p)
        if score > top:
            top, other = score, top
        elif score > other:
            other = score
        mass += n
        precision += p
        coverage += 1
    return best, rate, top, other, mass/positives, precision/len(words), coverage/len(words)


class EffectIndex:
    def __init__(self, axes):
        self.axes = tuple(axes)
        if len(self.axes) != len(set(self.axes)) or not self.axes:
            raise ValueError('need distinct handles')
        self.total = Counts()
        self.profiles = {k: (Counts(), Counts(), Counts()) for k in self.axes}

    def observe(self, sop, records, facts, reply):
        if not sop:
            return
        current = tokens(sop)
        hits = compatible(records, facts, self.axes)
        known = resolve(hits, self.axes)
        marked = match_effects(known, reply, {k for k, _ in facts})
        self.total.add(current)
        for kind, keys in enumerate(marked):
            for k in keys:
                self.profiles[k][kind].add(current)

    def features(self, sop, facts, vocabulary, *, displaced=False):
        query = tokens(sop)
        shown = {k for k, _ in facts}
        common = (self.total.size, len(shown), len(query[0]), len(query[1]),
                  *(int(word in query[0]) for word in vocabulary))
        rows = []
        for i, key in enumerate(self.axes):
            src = self.axes[(i+1) % len(self.axes)] if displaced else key
            x = [*common, int(key in shown)]
            for group in self.profiles[src]:
                x.extend((group.size, group.size/max(1, self.total.size)))
                for all_seen, hits, q in zip(self.total.bags, group.bags, query, strict=True):
                    x.extend(association(all_seen, hits, q, self.total.size, group.size))
            rows.append(x)
        # Relative evidence competes only within the current frame.
        x = np.array(rows, np.float32)
        start = len(common)+1
        return np.column_stack((x, x[:, start:]-x[:, start:].max(axis=0)))

    def project(self, sop, facts, vocabulary, model):
        if not sop or not self.total.size:
            return ()
        scores = model(self.features(sop, facts, vocabulary))
        return tuple(k for k, score in zip(self.axes, scores, strict=True) if score >= 0)


def lookup(axes, records, facts, requested):
    """Complete reads only. Keys absent on any surviving record prevent delivery."""
    if not requested or not set(requested).issubset(axes):
        return {}
    found = resolve(compatible(records, facts, axes), requested)
    return found if len(found) == len(requested) else {}


class _Read:
    """One isolated consultation of the supplied snapshot, with its actual proof."""
    def __init__(self, step, axes, records, facts, key, source):
        self.step, self.axes, self.records, self.facts = step, axes, records, facts
        self.key, self.source = key, source
        self.observed = None

    def consult(self, wires, turn, timeline):
        if turn.get('speaker') != 'user' or turn.get('index') != str(self.step):
            return None
        result = lookup(self.axes, self.records, self.facts, (self.key,))
        if not result:
            return None
        self.observed = result[self.key]
        return dict(owner='observation', field=self.key, status='found', value=self.observed,
                    turn=self.source, clause=self.key)


class _Checked:
    """The first use always invokes the reader, decoder and round trip."""
    def __init__(self, bot):
        self.surfaces = bot.surfaces
        self.cache = {}

    def get(self, text, default=None):
        if text not in self.cache:
            self.surfaces.renderer()
            self.cache[text] = self.surfaces._realize(text, None)
        return self.cache[text] or default


class ResultSession:
    """Opt-in session for a single read-only result at a time.

    A calibrated index proposes addresses. The existing dialogue VM handles
    every consultation. If a part fails, commit none of the partial reply.
    """
    def __init__(self, bot, index, vocabulary, model):
        self.bot, self.index = bot, index
        self.vocabulary, self.model = vocabulary, model
        self.checked = _Checked(bot)
        self.records, self.facts = (), ()
        self.calls = []
        self.source = None
        self.attachment = 0

    def attach(self, records, visible):
        self.records = [dict(r) for r in records]
        self.facts = [(k, tuple(vs)) for k, vs in visible]
        self.attachment += 1
        self.source = self.digest()

    def digest(self):
        import hashlib
        import json
        return hashlib.sha256(json.dumps(
            [self.records, self.facts], sort_keys=True).encode()).hexdigest()

    def execute(self, sop, goals, *, commit=False):
        from .. import Refused, serialize
        from . import chat, dialogue, toolvss, transactions

        self.calls = []
        if not sop or not goals:
            return None, 'no_read'
        if len(set(goals)) != len(goals):
            raise ValueError('duplicate goal')
        bot = self.bot
        texts, circuits, calls, proof = [], [], [], {}
        for key in goals:
            read = _Read(bot.index, self.index.axes, self.records, self.facts, key, self.source)
            kb = dict(bot.kb, source_matcher=read, certified=self.checked)
            vm = toolvss.begin(kb, sop, bot.index, history=bot.history, machine=chat.ChatVM)
            try:
                chat.recall(vm)
            except Refused:
                return None, 'uncertified' if read.observed is not None else 'unavailable'
            source = vm.proof['source']
            if source != (self.source, key, 'observation', key):
                raise ValueError('mismatched source')
            if not vm.halted or vm.answer_wire != vm.proof['output'][0]:
                raise ValueError('incomplete consultation')
            surface = dialogue.assertion(read.observed)
            if surface not in (read.observed, read.observed+'.'):
                return None, 'uncertified'
            if self.checked.get(surface)['output'] != surface:
                raise ValueError('changed value')
            texts.append(surface)
            circuits.append(serialize([vm.wmem[k] for k in vm.proof['output']]))
            proof[key] = read.observed
            calls.extend(vm.trace)
        if commit:
            output = transactions.scoped(circuits)
            history = dict(bot.history)
            for step, who, content in ((bot.index, 'user', sop), (bot.index+1, 'assistant', output)):
                for w in dialogue.turn(content, step, who):
                    if w.id in history:
                        raise ValueError('duplicate history item')
                    history[w.id] = w
            bot.history = history
            bot.previous = [sop, output]
            bot.index += 2
            bot.evidence = (self.source, tuple(goals))
            bot.calls = calls
            bot.explanation = dict(source=bot.evidence)
        self.calls = calls
        return dict(text=' '.join(texts), sentences=texts, circuits=circuits, source=self.source,
                    values=proof, status='complete', grounded=True), 'delivered'

    def ask(self, text):
        sop, = self.bot.reader.read([text])
        targets = self.index.project(sop, self.facts, self.vocabulary, self.model)
        self.proposed = targets
        result, reason = self.execute(sop, targets, commit=True)
        if result is not None:
            return result
        # A missing projection must not delegate to a policy trained on other labels.
        return dict(status='abstained', reason=reason, grounded=False)


def revealed(records, axes, text):
    """Recover unambiguous field/value witnesses from an observed surface alone."""
    pairs = {(k, r[k]) for r in records for k in axes if r.get(k)}
    matched, _, _ = match_effects({pair: pair[1] for pair in pairs}, text, set())
    visible = defaultdict(list)
    for key, value in sorted(matched):
        visible[key].append(value)
    return tuple((k, tuple(vs)) for k, vs in visible.items())


def new_coordinates(obs, axes, reply):
    rows = compatible(obs['rows'], obs['visible'], axes)
    seen = {k for k, _ in obs['visible']}
    return frozenset(k for k, _ in revealed(rows, axes, reply) if k not in seen)


class LocalMap(EffectIndex):
    """Read a single question using its schema and previous observable effects."""
    def __init__(self, schema, syntax, *, local=True):
        from .destinations import descriptor
        super().__init__(schema)
        self.local = local
        self.descriptors = np.stack([descriptor(k, syntax[schema[k]], True) for k in self.axes])

    def project(self, sop, facts, vocabulary, model):
        import torch
        from .destinations import query
        if not sop:
            return ()
        x, aux = query(sop, self.axes, facts, True)
        extra = np.arcsinh(self.features(sop, facts, vocabulary))
        if not self.local:
            extra.fill(0)
        device = next(model.parameters()).device
        with torch.inference_mode():
            index = torch.arange(len(self.axes), device=device)[None]
            scores = model(torch.as_tensor(x[None], device=device),
                           torch.as_tensor(self.descriptors, device=device), index,
                           torch.as_tensor(np.column_stack((aux, extra))[None], device=device))
            active = (scores[0] >= 0).tolist()
        return tuple(k for k, on in zip(self.axes, active, strict=True) if on)


def distinctive_terms(schema):
    """Assign each unambiguous schema word to its only coordinate in this frame."""
    owners = defaultdict(set)
    for field, description in schema.items():
        for token in pieces(field.replace('_', ' ')+' '+description):
            owners[token].add(field)
    return {token: next(iter(keys)) for token, keys in owners.items() if len(keys) == 1}


def echo_coordinates(obs, axes, reply, owners):
    """Training signal only. Agreement on an axis never determines its polarity."""
    def mentioned(text):
        return {owners[w] for w in pieces(text) if w in owners}

    echoed = mentioned(obs['utterance']) & mentioned(reply)
    echoed.difference_update(k for k, _ in obs['visible'])
    if not echoed:
        return frozenset()
    matches = compatible(obs['rows'], obs['visible'], axes)
    return frozenset(resolve(matches, echoed))


def boolean_anchors(schemas):
    """Public word filter from the offline labyrinthVSS BooleanTeacher."""
    frequency = Counter()
    for fields in schemas.values():
        for k, description in fields.items():
            frequency.update(set(pieces(k.replace('_', ' ')+' '+description)))
    limit = max(2, .06*sum(len(fields) for fields in schemas.values()))
    return {s: {w: k for w, k in distinctive_terms(fields).items()
                if len(w) >= 3 and frequency[w] <= limit}
            for s, fields in schemas.items()}


def boolean_echo(obs, axes, reply, owners):
    """Additional training targets only. The committed answer still requires a fresh read."""
    candidates = echo_coordinates(obs, axes, reply, owners)
    if not candidates:
        return frozenset()
    hits = compatible(obs['rows'], obs['visible'], axes)
    return frozenset(k for k, value in resolve(hits, candidates).items()
                     if value.casefold() in ('true', 'false'))
