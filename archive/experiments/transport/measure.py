"""Replay all decisions in both populations and account for each transported value."""
from collections import defaultdict
from dataclasses import replace
from itertools import groupby
import multiprocessing as mp
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

from data import readings, replay, split
from experiments.e37_planning.export import publish
from score import load, signature
from source import sha
from wirevm.tools import discourse as m
from wirevm.tools.transport import Atlas, Mapped, project
import reserve

ROOT = Path(__file__).parent
PATH = Path(os.getenv('Y', '../external-data/wirevm/transport'))
ARMS = ('original', 'context', 'relation')


def models():
    p = PATH/'transfer.npz'
    meta = json.loads((ROOT/'train.json').read_text())
    assert meta['sha256'] == sha(p.read_bytes())
    with np.load(p, allow_pickle=False) as f:
        return tuple(m.Forest(f, k) for k in ARMS[1:])


def choices(states, atlas, schema, transfer, policy):
    variants = [states, *project(states, atlas, transfer)]
    selected = [[p for p, _ in m.choose(ss, schema, policy)] for ss in variants]
    return variants, selected


def verify(p, opaque, rename, prefix):
    if p is None:
        assert opaque is None
        return
    assert p.name == opaque.name
    known = {l for e in prefix for l in e.links}
    for a, b in zip(p.bindings, opaque.bindings, strict=True):
        changed = replace(a, value=rename[a.value])
        if isinstance(a, Mapped):
            assert a.origin in known and a.destination == p.name[0]
            assert a.origin.field != a.field and a.origin.value == a.value
            assert a.step == a.origin.step and not isinstance(a.origin, Mapped)
            changed = replace(changed, origin=replace(a.origin, value=rename[a.value]))
        else:
            assert a in known
        assert changed == b


def decide(batch, vocab, atlas, schema, transfer, policy, seen):
    states, renamed, mappings = [], [], []
    for _, seq, _ in batch:
        mapping = {v: -i-1 for i, v in enumerate(dict.fromkeys(
            l.value for event in seq for l in event.links))}
        states.append(m.Position(seq, vocab))
        renamed.append(m.Position(m.renamed(seq, mapping), vocab))
        mappings.append(mapping)
    variants, selected = choices(states, atlas, schema, transfer, policy)
    _, check = choices(renamed, atlas, schema, transfer, policy)
    index = {c.name: c for c in schema}
    for i, (d, prefix, goal) in enumerate(batch):
        base = states[i]
        row = dict(dialogue=d, turn=base.now, positive=bool(goal),
                   unseen=bool(goal and goal[0][0] not in seen))
        values = {l.value for e in prefix for l in e.links}
        row['transferable'] = bool(goal and all(v in values for _, v in goal[1])
                                   and not base.possible(index[goal[0]], dict(goal[1])))
        visible = {s for s, _, _ in base.prev.marks} | {s for s, _ in base.prev.calls}
        row['in_frame'] = bool(goal and goal[0][0] in visible)
        for j, arm in enumerate(ARMS):
            state, p = variants[j][i], selected[j][i]
            verify(p, check[j][i], mappings[i], prefix)
            if p:
                assert state.possible(index[p.name], dict(p.signature[1]))
            possible = bool(goal and state.possible(index[goal[0]], dict(goal[1])))
            row[arm] = dict(exact=signature(p) == goal, possible=possible, active=bool(p),
                            method=bool(goal and p and p.name == goal[0]),
                            transported=bool(p and any(isinstance(l, Mapped) for l in p.bindings)))
            assert not row['original']['possible'] or possible
            assert not goal or not row[arm]['exact'] or possible
        yield row


def paired(rows, metric, name, baseline):
    by_d = defaultdict(lambda: [0, 0])
    gained = lost = 0
    for r in rows:
        diff = int(r[name][metric])-int(r[baseline][metric])
        gained += diff > 0
        lost += diff < 0
        cell = by_d[r['dialogue']]
        cell[0] += diff
        cell[1] += 1
    if not by_d:
        return None
    x = np.asarray(list(by_d.values()), dtype=np.int32)
    rng = np.random.default_rng(8417)
    deltas = []
    for _ in range(100):
        a, b = x[rng.integers(len(x), size=(100, len(x)))].sum(axis=1).T
        deltas.extend(a/b)
    return dict(gain=gained, loss=lost, delta=round((gained-lost)/len(rows), 6),
                interval=np.quantile(deltas, [.025, .975]).round(6).tolist())


def summary(rows, metric='exact'):
    out = dict(n=len(rows), metric=metric)
    for arm in ARMS:
        out[arm] = sum(r[arm][metric] for r in rows)
    for a, b in [('relation', 'original'), ('relation', 'context'), ('context', 'original')]:
        out[a+'_minus_'+b] = paired(rows, metric, a, b)
    return out


def report(rows):
    pos = [r for r in rows if r['positive']]
    neg = [r for r in rows if not r['positive']]
    old = [r for r in pos if r['original']['possible']]
    transfer = [r for r in pos if r['transferable']]
    complete = []
    for d, group in groupby(rows, key=lambda r: r['dialogue']):
        items = list(group)
        complete.append(dict(dialogue=d, **{a: dict(exact=all(r[a]['exact'] for r in items))
                                           for a in ARMS}))
    result = dict(positive=summary(pos), false_activations=summary(neg, 'active'),
                  unseen=summary([r for r in pos if r['unseen']]),
                  old_support=summary(old), other_role=summary(transfer),
                  complete=summary(complete), renaming_per_arm=len(rows),
                  other_role_in_frame=sum(r['in_frame'] for r in transfer))
    for a in ARMS:
        newly = [r for r in pos if r[a]['possible'] and not r['original']['possible']]
        assert all(r['in_frame'] and r['transferable'] for r in newly)
        result[a] = dict(available=sum(r[a]['possible'] for r in pos),
                         right_method=sum(r[a]['method'] for r in pos),
                         newly_available=len(newly), solved_new=sum(r[a]['exact'] for r in newly),
                         used_transfer=sum(r[a]['transported'] for r in rows),
                         exact_using_transfer=sum(r[a]['transported'] and r[a]['exact'] for r in pos),
                         false_using_transfer=sum(r[a]['transported'] for r in neg))
    return result


def evaluate_batch(i):
    ds, syntax, lex, data = _shared
    batch = [(d['dialogue_id'], seq, goal) for d in ds[i:i+100]
             for seq, goal, _ in replay(d, syntax, lex)]
    return list(decide(batch, *data))


def evaluate(name):
    global _shared
    started = time.monotonic()
    cat, ds = split(name)
    syntax = reserve.read() if name == 'dev' else readings(name, cat, ds)
    meta, policy = load('history')
    vocab, lex, schema = m.configuration(meta, cat)
    data = vocab, Atlas(cat), schema, models(), policy, set(meta['services'])
    rows = []
    _shared = ds, syntax, lex, data
    workers = int(os.getenv('TRANSPORT_JOBS', '1'))
    starts = range(0, len(ds), 100)
    # Independent whole dialogues. Preserve archive order for paired resampling.
    if workers > 1:
        with mp.get_context('fork').Pool(workers) as pool:
            for i, part in enumerate(pool.imap(evaluate_batch, starts)):
                rows.extend(part)
                if i % 5 == 0:
                    print(i*100, len(rows), round(time.monotonic()-started), flush=True)
    else:
        for i in starts:
            rows.extend(evaluate_batch(i))
    _shared = None
    (PATH/(name+'.json')).write_text(json.dumps(rows, separators=(',', ':')))
    scores = report(rows)
    if name == 'test':
        prev = json.loads((ROOT.parent/'discourse'/'results.json').read_text())
        for a, b, key in [('positive', 'positive', 'exact'), ('false_activations', 'negative', 'active')]:
            assert scores[a]['original'] == prev[b]['history'][key]
        assert scores['other_role']['n'] == 1728
    keys = ['positive', 'unseen', 'transferable', 'in_frame']
    metrics = ['exact', 'possible', 'active', 'method', 'transported']
    header = ['dialogue', 'turn', *keys, *[a+'_'+k for a in ARMS for k in metrics]]
    ledger = [(r['dialogue'], r['turn'], *(int(r[k]) for k in keys),
               *(int(r[a][k]) for a in ARMS for k in metrics)) for r in rows]
    scores['manifest'] = publish('toolVSS/transport-'+name+'-v1', header, ledger)
    (ROOT/(name+'.json')).write_text(json.dumps(scores, sort_keys=True, indent=2)+'\n')
    print(name, scores['positive'], round(time.monotonic()-started), flush=True)


if __name__ == '__main__':
    split_name, = sys.argv[1:]
    if split_name not in ('dev', 'test'):
        raise ValueError('choose dev or test')
    evaluate(split_name)
