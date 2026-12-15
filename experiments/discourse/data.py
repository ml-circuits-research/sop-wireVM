"""Build causal prefixes, surface evidence and disjoint dictionaries."""
from collections import Counter
import json

from source import HERE, files, sha, text
from wirevm.reading import Readings
from wirevm.tools import discourse as m
from wirevm.tools.discourse import contracts, fields, make_lexicon


def fold(d):
    return int(sha(d['dialogue_id'].encode()), 16) % 2


def split(name):
    schema, dialogues = [], []
    for _, filename, entries in files((name,)):
        if filename == 'schema.json':
            schema.extend(entries)
        else:
            dialogues.extend(entries)
    assert len({d['dialogue_id'] for d in dialogues}) == len(dialogues)
    return schema, dialogues


def pairs(d):
    for ask, reply in zip(d['turns'][::2], d['turns'][1::2], strict=True):
        assert (ask['speaker'], reply['speaker']) == ('USER', 'SYSTEM')
        yield ask, reply


def target(reply):
    calls = [(f['service'], f['service_call']) for f in reply['frames'] if 'service_call' in f]
    if not calls:
        return None
    (service, call), = calls
    return (service, call['method']), frozenset(call['parameters'].items())


def extract(rows, allowed):
    """Only for training. Read surface-to-role alternatives from speaker annotations."""
    aliases = [Counter(), Counter()]
    acts = set()
    for d in rows:
        counts = aliases[fold(d)]
        for ask, reply in pairs(d):
            for f in reply['frames']:
                acts.update(a['act'] for a in f['actions'])
            for f in ask['frames']:
                for action in f['actions']:
                    if action['slot'] not in allowed:
                        continue
                    surfaces, codes = action['values'], action['canonical_values']
                    if len(surfaces) != len(codes):
                        continue
                    for s, value in zip(surfaces, codes):
                        span = m.surface(s)
                        if span and value:
                            counts[span, action['slot'], value] += 1
    return aliases, tuple(sorted(acts))


def readings(name, schema, rows):
    r = Readings('rvss')
    manifest = json.loads((HERE/'source.json').read_text())
    messages = {text(ask) for d in rows for ask, _ in pairs(d)}
    for s in schema:
        messages.update(' '.join(c['description'].split()) for c in s['slots']+s['intents'])
    assert r.cache_key == manifest['reader']
    assert sha(json.dumps([(w, r.known[w]) for w in sorted(messages)]).encode()) == manifest[name]['digest']
    return r.known


def vocabulary(rows, syntax, acts):
    tags, shapes = Counter(), Counter()
    for d in rows:
        for ask, _ in pairs(d):
            sop = syntax[text(ask)]
            if sop:
                for w in m.parse(sop):
                    shapes[w.type, w.get('form', '')] += 1
                    for k, v in w.strings():
                        shapes[w.type, k, v.casefold()] += 1
                        tags[w.type, k] += 1
    return dict(acts=acts, shapes=tuple(x for x, _ in shapes.most_common(64)),
                tags=tuple(x for x, _ in tags.most_common(24)))


def replay(d, syntax, lexicon):
    events = []
    for i, (ask, reply) in enumerate(pairs(d)):
        txt = text(ask)
        events.append(m.user(2*i, txt, syntax[txt], lexicon))
        yield tuple(events), target(reply), txt
        events.append(m.observation(2*i+1, reply['frames']))
