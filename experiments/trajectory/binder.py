"""One binding model for every movement selector. Only recorded values teach it."""
from collections import Counter
import json
import time

import numpy as np

from prefixes import OUT, HERE, PLAN, SPLITS, source, read, timeline, sha
from wirevm.tools import trajectory as t, discourse as m


def side(name):
    return int(sha(name.encode()), 16) % 2


def aliases(rows):
    """Teach only literal mentions of argument values appearing in logged training calls."""
    maps = [Counter(), Counter()]
    for name, turns in rows:
        counts = maps[side(name)]
        for _, call in turns:
            if call:
                for field, value in call[1].items():
                    span = m.surface(value)
                    if span:
                        counts[span, field, value] += 1
    return maps


def observations(turns, syntax, methods, lexicon, codec=None):
    events = []
    for i, (before, call), u, old in timeline(turns):
        if i:
            events.append(t.event(i-1, before, syntax[before], lexicon, 'SYSTEM', call, codec))
        events.append(t.event(i, u, syntax[u], lexicon, 'USER', codec=codec))
        if old is not None:
            yield i, methods[old[0]], m.Position(events, t.vocabulary())


def metadata(counts):
    return [[*k, n] for k, n in sorted(counts.items())]


def inference(params, catalog):
    d = json.loads(params['aliases'].item())
    counts = Counter({(tuple(words), field, value): n for words, field, value, n in d})
    return m.make_lexicon(catalog, counts), m.Forest(params, 'bind')


def fit(extension=None, report_dir=HERE):
    from experiments.discourse.fit import train
    started = time.monotonic()
    schema, rows = source('train')
    syntax, info = read(rows)
    methods = t.coordinates(schema)
    counts = aliases(rows)
    lexicons = [m.make_lexicon(schema, c) for c in counts]
    codecs = [extension(c, schema) if extension else None for c in counts]
    label = 'framed' if extension else 'binder'
    samples = []
    local = 0
    for name, turns in rows:
        for i, menu, state in observations(turns, syntax, methods, lexicons[1-side(name)], codecs[1-side(name)]):
            call = turns[i+1][1]
            if call and call[0][0] == menu[0].service:
                local += 1
                c, = [c for c in menu if c.name == call[0]]
                for links, features in state.bindings(c):
                    w = links[-1]
                    samples.append([int(call[1].get(w.field) == w.value), *features])
    data = np.asarray(samples, np.float32)
    params = train(data[:, 1:], data[:, 0].astype(np.uint8), 'bind')
    all_counts = counts[0]+counts[1]
    params['aliases'] = np.asarray(json.dumps(metadata(all_counts), separators=(',', ':')).encode())
    dest = OUT/(label+'.npz')
    np.savez_compressed(dest, **params)
    report = dict(protocol=PLAN, train=info, aliases=len(all_counts), local=local,
                  candidates=len(data), positives=int(data[:, 0].sum()), sha256=sha(dest.read_bytes()),
                  bytes=dest.stat().st_size, seconds=round(time.monotonic()-started, 2))
    (report_dir/(label+'.json')).write_text(json.dumps(report, indent=2)+'\n')
    print(label, report, flush=True)


def bindings(inputs, scorer):
    """Compute possibilities without seeing which movement was recorded."""
    jobs = []
    offsets = [0]
    features = []
    for state, menu in inputs:
        for method in menu:
            jobs.append((state, method))
            if all(k in state.links for k in method.required):
                features.extend(f for _, f in state.bindings(method))
            offsets.append(len(features))
    scores = scorer(features)
    by_state = {}
    for (state, method), lo, hi in zip(jobs, offsets[:-1], offsets[1:], strict=True):
        proposal = t.select_bindings(state, method, scores[lo:hi])
        by_state.setdefault(state, []).append(proposal)
    return [by_state[s] for s, _ in inputs]


def freeze(split, extension=None, report_dir=HERE, suffix=None):
    label = 'framed' if extension else 'binder'
    fit_info = json.loads((report_dir/(label+'.json')).read_text())
    assert fit_info['protocol'] == PLAN and sha((OUT/(label+'.npz')).read_bytes()) == fit_info['sha256']
    schema, rows = source(split)
    syntax, info = read(rows)
    methods = t.coordinates(schema)
    with np.load(OUT/(label+'.npz'), allow_pickle=False) as params:
        lexicon, scorer = inference(params, schema)
        counts = Counter({(tuple(span), k, v): n for span, k, v, n in json.loads(params['aliases'].item())})
    codec = extension(counts, schema) if extension else None
    batch, keys, proposals = [], [], []
    for name, turns in rows:
        for i, menu, state in observations(turns, syntax, methods, lexicon, codec):
            keys.append((name, i))
            batch.append((state, menu))
        if len(batch) >= 512:
            proposals.extend(bindings(batch, scorer))
            batch = []
    proposals.extend(bindings(batch, scorer))
    assert len(keys) == len(proposals)
    data = [[None if p is None else [p.name, [[l.field, l.value, l.step, l.act] for l in p.bindings]]
             for p in opts] for opts in proposals]
    raw = json.dumps(data, separators=(',', ':')).encode()
    if suffix is None:
        suffix = '-bindings' if not extension else '-'+extension.__name__
    (OUT/(split+suffix+'.json')).write_bytes(raw)
    return dict(inputs=info, keys=sha(json.dumps(keys).encode()), sha256=sha(raw))


if __name__ == '__main__':
    fit()
    results = {split: freeze(split) for split in SPLITS[1:]}
    (HERE/'bindings.json').write_text(json.dumps(results, indent=2)+'\n')
