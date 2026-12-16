"""Estimate a finite map without goals, then try a new ordered destination.

Only collect() and evaluate() have access to private positions. The learner
sees recorded moves and marks plus, in the active setting, a reset probe.
"""
from collections import deque
from functools import lru_cache
import json
import random

from wirevm.tools.learn_map import Chart, Explorer, Unobserved, distinguish, plan
from wirevm.tools.navigation import MapLimit

ACTIONS = (0, 1)
COUNTS = (1, 4, 16)


def rng(kind, index):
    return random.Random(f'maze-v1:{kind}:{index}')


def hidden(index):
    r = rng('map', index)
    n = 64
    while True:
        cols = [r.sample(range(n), n) for _ in ACTIONS]
        found = {0}
        pending = [0]
        while pending:
            x = pending.pop()
            for c in cols:
                if c[x] not in found:
                    found.add(c[x])
                    pending.append(c[x])
        if len(found) == n:
            return Chart(tuple(x % 4 for x in range(n)),
                         tuple(dict(enumerate(row)) for row in zip(*cols)))


def destination(index):
    r = rng('goal', index)
    seq = [0]
    for _ in range(10):
        seq.append(r.choice([a for a in range(4) if a != seq[-1]]))
    return tuple(seq[1:])


def collect(truth, index):
    r = rng('walk', index)
    walks = []
    for _ in range(max(COUNTS)):
        state = 0
        path = []
        for _ in range(256):
            action = r.choice(ACTIONS)
            state = truth.edges[state][action]
            path.append((action, truth.marks[state]))
        walks.append(tuple(path))
    return truth.marks[0], walks


def evidence(origin, walks):
    known = {(): origin}
    for walk in walks:
        prefix = ()
        for action, mark in walk:
            prefix += (action,)
            if known.setdefault(prefix, mark) != mark:
                raise ValueError('inconsistent evidence')
    return known


def mismatch(chart, walks):
    shortest = None
    for walk in walks:
        state = 0
        for i, (action, mark) in enumerate(walk):
            if shortest is not None and i+1 >= len(shortest):
                break
            state = chart.edges[state].get(action)
            if state is None or chart.marks[state] != mark:
                shortest = tuple(a for a, _ in walk[:i+1])
                break
    return shortest


def infer(known, walks, replay=None):
    extra = []

    def probe(word):
        if word in known:
            return known[word]
        if replay is None:
            raise Unobserved(word)
        extra.append(word)
        return replay(word)

    learner = Explorer(ACTIONS, probe, limit=50_000)
    try:
        chart = learner.learn(lambda h: mismatch(h, walks))
        status = 'returned'
    except (Unobserved, MapLimit) as exc:
        chart, status = None, type(exc).__name__
    return chart, extra, status


def with_progress(chart, target):
    # Positions in the product space are (location, number of landmarks hit).
    width = len(target) + 1
    marks, rows = [], []
    for x, row in enumerate(chart.edges):
        for j in range(width):
            marks.append((chart.marks[x], j))
            rows.append({a: width*y+j+int(j < len(target) and chart.marks[y] == target[j])
                         for a, y in row.items()})
    return Chart(tuple(marks), tuple(rows))


def route(charts, target):
    final = {(v, len(target)) for v in range(4)}
    return plan([with_progress(c, target) for c in charts], [final], limit=100_000)


def remaining(chart, total):
    # Exact single-map lower bounds for the two restricted policy classes.
    reverse = [[] for _ in chart.marks]
    dist = {}
    for x, row in enumerate(chart.edges):
        if chart.marks[x][1] == total:
            dist[x] = 0
        for y in row.values():
            reverse[y].append(x)
    queue = deque(dist)
    while queue:
        y = queue.popleft()
        for x in reverse[y]:
            if x not in dist:
                dist[x] = dist[y]+1
                queue.append(x)
    return dist


def restricted(charts, target, budget, current):
    # At a fixed time there are only two deterministic executions. If the
    # allowed inputs coincide, a deterministic policy must choose equal actions.
    left, right = (with_progress(c, target) for c in charts)
    dl, dr = (remaining(c, len(target)) for c in (left, right))

    @lru_cache(None)
    def feasible(x, y, steps):
        if dl.get(x, steps+1) > steps or dr.get(y, steps+1) > steps:
            return False
        if not dl[x] and not dr[y]:
            return True
        split = current and left.marks[x] != right.marks[y]
        return any(feasible(xx, yy, steps-1)
                   for a, xx in left.edges[x].items()
                   for b, yy in right.edges[y].items() if split or a == b)

    return feasible(0, 0, budget)


def execute(policy, target, truth):
    state, progress, word = 0, 0, ()
    pos = policy.start
    while progress < len(target):
        moves = policy.optimal(pos)
        if not moves:
            return None
        a = min(moves)
        word += (a,)
        state = truth.edges[state][a]
        mark = truth.marks[state]
        progress += int(mark == target[progress])
        try:
            pos = policy.advance(pos, a, (mark, progress))
        except ValueError:
            return None
    return word


def fit(truth, logs, count):
    origin, walks = logs
    walks = walks[:count]
    known = evidence(origin, walks)
    passive, _, passive_status = infer(known, walks)
    active, extra, active_status = infer(known, walks, truth.observe)
    paths = [tuple(a for a, _ in walk) for walk in walks] + extra
    return passive, active, paths, dict(passive=passive_status, active=active_status,
                                       probes=len(extra), steps=sum(map(len, extra)))


def evaluate(pair, target, fits, optimum):
    records, guesses = [], []
    for chart, (passive, active, _, info) in zip(pair, fits, strict=True):
        def exact(c):
            return c is not None and distinguish(chart, c) is None
        records.append(dict(info, passive_exact=exact(passive), active_exact=exact(active)))
        guesses.append(active)
    report = dict(maps=records, optimal=False, novel_optimal=False)
    if None in guesses:
        return report
    policy = route(guesses, target)
    paths = [execute(policy, target, c) for c in pair]
    report['lengths'] = [len(w) if w is not None else None for w in paths]
    if None not in paths:
        worst = max(map(len, paths))
        assert worst >= optimum
        report['optimal'] = worst == optimum
        report['novel_optimal'] = report['optimal'] and all(
            not any(p[:len(w)] == w for p in fit[2])
            for w, fit in zip(paths, fits, strict=True))
    return report


def experiment(i):
    pair = [hidden(j) for j in (2*i, 2*i+1)]
    logs = [collect(c, 2*i+k) for k, c in enumerate(pair)]
    fits = {n: [fit(c, log, n) for c, log in zip(pair, logs, strict=True)]
            for n in COUNTS}
    target = destination(i)
    oracle = route(pair, target)
    d = oracle.distance(oracle.start)
    assert max(len(execute(oracle, target, c)) for c in pair) == d
    fixed = restricted(pair, target, d, False)
    current = restricted(pair, target, d, True)
    assert not fixed or current
    return dict(index=i, target=target, optimum=d, fixed=fixed, current=current,
                volumes={n: evaluate(pair, target, fits[n], d) for n in COUNTS})


def summary(rows):
    result = dict(pairs=len(rows), fixed=sum(r['fixed'] for r in rows),
                  current=sum(r['current'] for r in rows), volumes={})
    for n in COUNTS:
        trials = [r['volumes'][n] for r in rows]
        maps = [m for t in trials for m in t['maps']]
        totals = {k: sum(m[k] for m in maps)
                  for k in ('probes', 'steps', 'passive_exact', 'active_exact')}
        for label in ('passive', 'active'):
            totals[label] = {s: sum(m[label] == s for m in maps)
                             for s in sorted({m[label] for m in maps})}
        for k in ('optimal', 'novel_optimal'):
            totals[k] = sum(t[k] for t in trials)
        totals['optimal_requiring_memory'] = sum(
            t['optimal'] and not r['current'] for t, r in zip(trials, rows, strict=True))
        result['volumes'][n] = totals
    return result


if __name__ == '__main__':
    rows = [experiment(i) for i in range(64)]
    print(json.dumps(summary(rows), sort_keys=True))
    with open('experiments/navigation/reconstruction.json', 'w') as f:
        f.write('{"summary": '+json.dumps(summary(rows), sort_keys=True)+', "pairs": [\n')
        f.write(',\n'.join(json.dumps(r, sort_keys=True) for r in rows))
        f.write('\n]}\n')
