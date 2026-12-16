"""Count first-call completions if a private checker supplies a legal prefix."""
import argparse
from collections import Counter
from itertools import groupby
import json

from score_actions import HEADER, rows_from, HERE, q


def control(rows, ref):
    out = Counter()
    for _, items in groupby(rows, lambda r: r['dialogue']):
        path = list(items)
        n = path[0]['depth']
        if n < 3:
            continue
        out['n'] += 1
        targets = [r['target'] for r in path]
        assert len(path) <= n and all(targets[:-1])
        assert all(r['turn'] == 2*i and r['depth'] == n for i, r in enumerate(path))
        if not targets[-1]:
            # Imposing an unavailable action is forbidden, even at the opening.
            out['unsupported_call' if len(path) == n else 'unsupported_intervention'] += 1
            continue
        assert len(path) == n and path[-1]['kind'] == 3
        out['reachable'] += 1
        correct = [r['memory'] == r['target'] for r in path]
        out['unassisted'] += all(correct)
        out['given_first'] += all(correct[1:])
        out['given_all_interventions'] += correct[-1]
        out['given_call_only'] += all(correct[:-1])
        out['wrong_both'] += not any((all(correct[:-1]), correct[-1]))
    assert out['unassisted'] == ref['two_or_more']['totals'][1]
    assert out['n'] == ref['two_or_more']['n']
    assert out['reachable'] == ref['attainable']['two_or_more']
    assert out['reachable'] + out['unsupported_call'] + out['unsupported_intervention'] == out['n']
    assert out['unassisted'] <= out['given_first'] <= out['given_all_interventions']
    assert out['given_call_only'] + out['given_all_interventions'] - out['unassisted'] + out['wrong_both'] == out['reachable']
    return out


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify', action='store_true')
    check = cli.parse_args().verify
    source = q.load(HERE/'results.json')
    result = {}
    for split in ('dev', 'test'):
        ref = source[split]
        rows = rows_from('matched-interventions-'+split, ref['manifest'], HEADER)
        result[split] = dict(control(rows, ref), manifest=ref['manifest'])
    dest = HERE/'prefix_control.json'
    if check:
        assert q.load(dest) == result
    else:
        dest.write_text(json.dumps(result, indent=2)+'\n')
    print(result)
