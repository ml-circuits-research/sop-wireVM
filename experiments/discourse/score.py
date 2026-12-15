"""Score next movements after grounding, never use future motion for discovery."""
from collections import defaultdict
from itertools import groupby
import json
import time

import numpy as np

from experiments.e37_planning.export import publish

from data import pairs, readings, replay, split, target
from wirevm.tools.discourse import configuration, choose
from source import CACHE, HERE, sha, text
from wirevm.tools import discourse as m

ARMS = ('recent', 'history')


def load(arm):
    path = CACHE/(arm+'.npz')
    report = json.loads((HERE/(arm+'.json')).read_text())
    assert sha(path.read_bytes()) == report['sha256']
    with np.load(path, allow_pickle=False) as f:
        meta = json.loads(f['meta'].item())
        models = m.Forest(f, 'move'), m.Forest(f, 'link')
    return meta, models


def signature(proposal):
    return proposal.signature if proposal else None


def evaluate(arm, batch, vocab, schema, models):
    events = [prefix if arm == 'history' else prefix[-2:] for _, prefix, _, _ in batch]
    states = [m.Position(seq, vocab) for seq in events]
    index = {c.name: c for c in schema}
    outputs = choose(states, schema, models)
    mappings = [{v: -(i+1) for i, v in enumerate(dict.fromkeys(
        l.value for e in seq for l in e.links))} for seq in events]
    other = [m.Position(m.renamed(seq, mapping), vocab)
             for seq, mapping in zip(events, mappings, strict=True)]
    renamed = choose(other, schema, models)
    results = []
    for row, seq, state, pair, mapping, renamed_pair in zip(
            batch, events, states, outputs, mappings, renamed, strict=True):
        for original, changed in zip(pair, renamed_pair, strict=True):
            if original is None:
                assert changed is None
            else:
                assert set(original.bindings) <= {l for e in seq for l in e.links}
                assert changed.name == original.name
                assert changed.bindings == tuple(m.replace(l, value=mapping[l.value])
                                                 for l in original.bindings)
                assert state.possible(index[original.name], dict(original.signature[1]))
        goal = row[2]
        prediction, latest = pair
        reached = bool(goal and state.possible(index[goal[0]], dict(goal[1])))
        exact = signature(prediction) == goal
        assert not goal or not exact or reached
        right_operation = bool(goal and prediction and goal[0] == prediction.name)
        results.append(dict(exact=exact, possible=reached, active=bool(prediction),
                            method=right_operation, method_possible=right_operation and reached,
                            latest=signature(latest) == goal))
    return results


def interval(rows):
    by_dialogue = defaultdict(lambda: [0, 0])
    for r in rows:
        counts = by_dialogue[r['dialogue']]
        counts[0] += int(r['history']['exact'])-int(r['recent']['exact'])
        counts[1] += 1
    if not by_dialogue:
        return None
    x = np.array(list(by_dialogue.values()))
    rng = np.random.default_rng(8417)
    deltas = []
    for _ in range(100):
        ids = rng.integers(len(x), size=(100, len(x)))
        a, b = x[ids].sum(axis=1).T
        deltas.extend(a/b)
    low, high = np.quantile(deltas, [.025, .975])
    return [round(float(v), 6) for v in (x[:, 0].sum()/len(rows), low, high)]


def counts(rows):
    summary = dict(n=len(rows), dialogues=len({r['dialogue'] for r in rows}),
                   paired_delta_95=interval(rows))
    for arm in ARMS:
        summary[arm] = {k: sum(r[arm][k] for r in rows)
                        for k in ('possible', 'active', 'method', 'method_possible', 'latest', 'exact')}
    summary['gained'] = sum(r['history']['exact'] and not r['recent']['exact'] for r in rows)
    summary['lost'] = sum(r['recent']['exact'] and not r['history']['exact'] for r in rows)
    return summary


def report(rows):
    positives = [r for r in rows if r['positive']]
    impossible = [r for r in positives if not r['history']['possible']]
    negative = [r for r in rows if not r['positive']]
    assert all(not r['recent']['possible'] or r['history']['possible'] for r in rows)
    def both(r):
        return r['recent']['possible'] and r['history']['possible']
    complete = []
    for d, items in groupby(rows, key=lambda r: r['dialogue']):
        part = list(items)
        complete.append(dict(dialogue=d, **{a: dict(exact=all(r[a]['exact'] for r in part))
                                           for a in ARMS}))
    return dict(positive=counts(positives), negative=counts(negative),
                new_service=counts([r for r in positives if r['new_service']]),
                seen_service=counts([r for r in positives if not r['new_service']]),
                older_needed=counts([r for r in positives if r['history']['possible'] and not both(r)]),
                both=counts([r for r in positives if both(r)]),
                impossible=counts(impossible),
                conflicting_user=counts([r for r in positives if r['conflict']]),
                conflicting_negative=counts([r for r in negative if r['conflict']]),
                complete=dict(n=len(complete), paired_delta_95=interval(complete),
                              **{arm: sum(r[arm]['exact'] for r in complete) for arm in ARMS}),
                renaming_checks_per_arm=len(rows))


def score():
    start = time.monotonic()
    catalog, dialogs = split('test')
    syntax = readings('test', catalog, dialogs)
    meta, model1 = load('recent')
    check, model2 = load('history')
    assert meta == check
    vocab, lex, schema = configuration(meta, catalog)
    labels = defaultdict(set)
    for d in dialogs:
        for ask, reply in pairs(d):
            labels[text(ask)].add(target(reply))
    seen = set(meta['services'])
    rows = []
    for i in range(0, len(dialogs), 100):
        batch = [(d['dialogue_id'], *entry) for d in dialogs[i:i+100]
                 for entry in replay(d, syntax, lex)]
        a = evaluate('recent', batch, vocab, schema, model1)
        b = evaluate('history', batch, vocab, schema, model2)
        for (did, prefix, goal, txt), x, y in zip(batch, a, b, strict=True):
            rows.append(dict(dialogue=did, turn=prefix[-1].step, positive=bool(goal),
                             new_service=bool(goal and goal[0][0] not in seen),
                             conflict=len(labels[txt]) > 1, recent=x, history=y))
        if i % 500 == 0:
            print(i, len(rows), round(time.monotonic()-start), flush=True)
    result = report(rows)
    keys = ['positive', 'new_service', 'conflict']
    fields = ['possible', 'active', 'method', 'method_possible', 'latest', 'exact']
    header = ['dialogue', 'turn', *keys, *[a+'_'+k for a in ARMS for k in fields]]
    ledger = [(r['dialogue'], r['turn'], *(int(r[k]) for k in keys),
               *(int(r[a][k]) for a in ARMS for k in fields)) for r in rows]
    result['manifest'] = publish('toolVSS/discourse-v1', header, ledger)
    print(json.dumps(result, indent=2))
    (HERE/'results.json').write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    (CACHE/'ledger.json').write_text(json.dumps(rows, sort_keys=True, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    score()
