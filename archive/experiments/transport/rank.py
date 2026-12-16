"""Post-score diagnosis only. Give away how many new edges are needed.

Optional oracles identify the axes, or the values, but never their partners.
Count strict rankings and optimistic ties separately. These results cannot
be used as extra recovered calls.
"""
from collections import Counter, defaultdict
from math import comb
import json
import sys

import numpy as np

from data import readings, replay, split
from score import load
from measure import ROOT, PATH, models
from wirevm.tools import discourse as m
from wirevm.tools.transport import Atlas, candidates
import reserve


def assess(rows, desired, features, scores, totals, condition):
    groups = defaultdict(list)
    for i, (service, role, links, _, _) in enumerate(rows):
        edge = (service, role, links[0].value)
        bucket = {'axes_given': edge[:2], 'values_given': edge[2], 'count_only': None}[condition]
        groups[bucket].append((i, edge in desired))
    strict = possible = True
    collision = False
    chance = 1.
    for group in groups.values():
        good = [i for i, truth in group if truth]
        bad = [i for i, truth in group if not truth]
        if not good or not bad:
            continue
        chance /= comb(len(group), len(good))
        gap = min(scores[i] for i in good) - max(scores[i] for i in bad)
        strict &= bool(gap > 0)
        possible &= bool(gap >= 0)
        collision |= any(np.array_equal(features[i], features[j]) for i in good for j in bad)
    totals['n'] += 1
    if chance == 1.:
        totals['no_competition'] += 1
        return
    totals['contested'] += 1
    totals['chance'] += chance
    totals['identical_features'] += collision
    totals['strict'] += strict
    totals['optimistic'] += possible
    return strict


def diagnose(name):
    catalog, ds = split(name)
    syntax = reserve.read() if name == 'dev' else readings(name, catalog, ds)
    meta, _ = load('history')
    vocab, lexicon, _ = m.configuration(meta, catalog)
    atlas = Atlas(catalog)
    selected = {(r['dialogue'], r['turn']) for r in json.loads((PATH/(name+'.json')).read_text())
                if r['transferable'] and r['in_frame']}
    prefix = [r for d in ds for r in replay(d, syntax, lexicon)
              if (d['dialogue_id'], r[0][-1].step) in selected]
    batches = []
    for events, goal, _ in prefix:
        state = m.Position(events, vocab)
        options = list(candidates(state, atlas))
        desired = {(goal[0][0], k, v) for k, v in goal[1] if v not in state.links.get(k, {})}
        assert desired and desired <= {(s, k, ls[0].value) for s, k, ls, _, _ in options}
        batches.append((options, desired))
    assert len(batches) == len(selected)
    out = {}
    for arm, forest in zip(('context', 'relation'), models(), strict=True):
        totals = defaultdict(Counter)
        features = np.array([base+desc if arm == 'relation' else base
                             for rows, _ in batches for _, _, _, base, desc in rows], dtype=np.float32)
        scores = forest(features)
        start = 0
        profiles = defaultdict(Counter)
        for rows, desired in batches:
            sl = slice(start, start+len(rows))
            for condition in ('count_only', 'axes_given', 'values_given'):
                hit = assess(rows, desired, features[sl], scores[sl], totals[condition], condition)
                if condition == 'count_only':
                    service = next(iter(desired))[0]
                    key = service, tuple(sorted(k for _, k, _ in desired))
                    profiles[key]['n'] += 1
                    profiles[key]['strict'] += bool(hit)
            start += len(rows)
        assert start == len(scores)
        frequencies = [v['n'] for v in profiles.values()]
        profiles_out = Counter()
        for (service, roles), counts in profiles.items():
            category = 'seen' if service in meta['services'] else 'new'
            for key, value in counts.items():
                profiles_out[category+'_'+key] += value
        ranking = sorted(profiles.values(), key=lambda v: -v['n'])
        totals['profiles'] = dict(groups=len(ranking), largest=ranking[0],
            top_three_count=sum(v['n'] for v in ranking[:3]),
            effective_count=sum(frequencies)**2/sum(f*f for f in frequencies),
            macro_strict=sum(v['strict']/v['n'] for v in ranking)/len(ranking), **profiles_out)
        out[arm] = totals
    print(name, out)
    (ROOT/(name+'-rank.json')).write_text(json.dumps(out, indent=2, sort_keys=True)+'\n')


if __name__ == '__main__':
    diagnose(sys.argv[1])
