"""Describe omissions inside strict failures. Keep the primary score unchanged."""
from collections import Counter
import json

from clarify import ROOT, OUT, SPLITS, sha
from score_automatic import reference


def kind(values, truth):
    if not truth:
        return 'unsolicited'
    if values == truth:
        return 'complete'
    if values.items() < truth.items():
        return 'subset'
    if truth.items() < values.items():
        return 'superset'
    return 'other'


def run(split, cases):
    _, refs = reference(split)
    direct, menus = Counter(), Counter()
    for item in cases:
        gold = refs[tuple(item['key'])]
        if item['direct']:
            direct[kind(item['direct'], gold)] += 1
        if not item['depth']:
            continue
        if not gold:
            menus['unsolicited'] += 1
            continue
        possible = {i for i, r in enumerate(item['hits']) if gold.items() <= r.items()}
        outcomes = {kind(branch['values'], gold) for branch in item['branches']
                    if possible.intersection(branch['cells'])}
        label = 'no_witness' if not outcomes else 'mixed' if len(outcomes)>1 else outcomes.pop()
        menus[label] += 1
    return dict(direct=direct, additional=menus)


if __name__ == '__main__':
    ref = json.loads((ROOT/'clarification.json').read_text())
    result = {}
    for split in SPLITS:
        raw = (OUT/(split+'.json')).read_bytes()
        assert sha(raw) == ref['hashes'][split]
        result[split] = run(split, json.loads(raw))
    print(result)
    (ROOT/'partial.json').write_text(json.dumps(result, indent=2)+'\n')
