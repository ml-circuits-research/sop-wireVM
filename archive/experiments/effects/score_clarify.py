"""Score already frozen actions. A simulated choice never becomes a logged reply."""
from collections import Counter
import json
from clarify import ROOT, OUT, SPLITS, sha
from measure import compare
from score_automatic import reference
from experiments.e37_planning.export import publish


def grade(item, truth):
    direct, goals = item['direct'], item['goals']
    depth = item['depth']
    correct = bool(direct) and direct == truth
    wrong = bool(truth and direct and not correct)
    row = dict(dialogue=item['key'][0], turn=item['key'][1], count=len(truth),
               exact=int(set(goals) == set(truth)), direct=int(correct), wrong=int(wrong),
               unsolicited=int(not truth and bool(direct)), depth=depth,
               rejected=int(item.get('failure') == 'branch_uncertified'),
               leaves=len(item['branches']), witness=0, recovered=0, extra_wrong=0,
               unknown=0, all_choices=0, extra_unsolicited=int(not truth and depth>0))
    if depth and truth:
        # Every complete selection is scored, including possible rows not seen in the dialogue.
        answers = {j: b['values'] for b in item['branches'] for j in b['cells']}
        hits = item['hits']
        assert set(answers) == set(range(len(hits)))
        row['all_choices'] = int(all(answers[j] == {k: r.get(k) for k in truth}
                                     for j, r in enumerate(hits)))
        witnesses = [j for j, r in enumerate(hits) if all(r.get(k) == v for k, v in truth.items())]
        row['witness'] = len(witnesses)
        if not row['exact']:
            row['extra_wrong'] = 1
        elif not witnesses:
            row['unknown'] = 1
        elif all(answers[j] == truth for j in witnesses):
            row['recovered'] = 1
        else:
            row['extra_wrong'] = 1
    return row


def summary(rows):
    report = dict(n=len(rows), dialogues=len({r['dialogue'] for r in rows}))
    for k in ('exact', 'direct', 'wrong', 'unsolicited', 'rejected', 'leaves', 'all_choices'):
        report[k] = sum(r[k] for r in rows)
    for depth in (1, 2):
        menus = [r for r in rows if 0 < r['depth'] <= depth]
        values = {k: sum(r[k] for r in menus) for k in
                  ('recovered', 'extra_wrong', 'unknown', 'extra_unsolicited')}
        assert sum(values.values()) == len(menus)
        paired = [dict(dialogue=r['dialogue'], direct_success=r['direct'],
                       path_success=r['direct']+r['recovered']*(r['depth'] <= depth)) for r in rows]
        report[str(depth)] = dict(menus=len(menus), **values,
                                  change=compare(paired, 'success', 'path', 'direct'))
    return report


def score(split, cases, publish_rows):
    _, refs = reference(split)
    assert set(refs) == {tuple(c['key']) for c in cases}
    rows = [grade(c, refs[tuple(c['key'])]) for c in cases]
    losses = Counter()
    for r, c in zip(rows, cases, strict=True):
        if not r['count']:
            continue
        if not r['exact']:
            losses['projection'] += 1
        elif r['direct']:
            losses['correct'] += 1
        elif c['reason'] == 'uncertified':
            losses['renderer_stopped_first'] += 1
        else:
            losses['unavailable_or_wrong_value'] += 1
    result = dict(requests=summary([r for r in rows if r['count']]),
                  multiple=summary([r for r in rows if r['count'] > 1]),
                  empty=summary([r for r in rows if not r['count']]), first_stop=losses)
    if publish_rows:
        result['manifest'] = publish('toolVSS/choices-'+split+'-v1', tuple(rows[0]),
                                     [tuple(r.values()) for r in rows])
    return result


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--publish', action='store_true')
    args = p.parse_args()
    frozen = json.loads((OUT/'frozen.json').read_text())
    assert frozen['protocol'] == sha((ROOT/'clarification.md').read_bytes())
    loaded = {}
    for s in SPLITS:
        raw = (OUT/(s+'.json')).read_bytes()
        assert frozen[s] == sha(raw)
        loaded[s] = json.loads(raw)
    results = {s: score(s, loaded[s], args.publish) for s in SPLITS}
    print(json.dumps(results))
    target = ROOT if args.publish else OUT
    (target/'clarification.json').write_text(json.dumps(
        dict(hashes=frozen, results=results), indent=2)+'\n')
