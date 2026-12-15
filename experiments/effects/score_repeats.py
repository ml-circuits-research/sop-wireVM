"""Delivery metrics for paired initializations. No refitting or threshold selection."""
import json
from repeats import OUT, SEEDS, SPLITS, ARMS, a
from score_automatic import reference
from measure import assess, compare, parent
from wirevm.tools.dialogue import assertion
from wirevm.tools.effects import EffectIndex, ResultSession, lookup


def summarize(rows):
    results = {}
    for name, subset, metric in (
        ('multiple', [r for r in rows if r['count'] > 1], 'correct'),
        ('correct', [r for r in rows if r['count']], 'correct'),
        ('wrong', [r for r in rows if r['count']], 'wrong'),
        ('unsolicited', [r for r in rows if not r['count']], 'spoken'),
        ('new', [r for r in rows if r['count'] and r['new']], 'correct'),
        ('seen', [r for r in rows if r['count'] and not r['new']], 'correct'),
    ):
        paired = []
        for seed in SEEDS:
            paired.append([sum(r[seed, arm][metric] for r in subset) for arm in ARMS])
        grouped = [dict(dialogue=r['dialogue'], **{
            arm+'_'+metric: sum(r[seed, arm][metric] for seed in SEEDS) for arm in ARMS
        }) for r in subset]
        effect = compare(grouped, metric, 'boolean', 'combined')
        results[name] = dict(n=len(subset), paired=paired,
                             delta_and_interval=[round(d/len(SEEDS), 6) for d in effect])
    return results


def score(split, frozen):
    data, _, syntax = a.read(split)
    cases = [r for r in data['rows'] if a.half(r)]
    assert [list(a.key(r)) for r in cases] == frozen['keys']
    seen, refs = reference(split)
    assert set(refs) == set(map(a.key, cases))
    indices = {s: EffectIndex(fields) for s, fields in data['schema'].items()}
    choices = frozen['decisions']
    surfaces = set()
    for i, row in enumerate(cases):
        obs = row['obs']
        axes = indices[obs['service']].axes
        requested = {tuple(pair[arm][i]) for pair in choices.values() for arm in ARMS}
        for goals in requested:
            values = lookup(axes, obs['rows'], obs['visible'], goals)
            surfaces.update(assertion(v) for v in values.values())
    bot = parent()
    bot.reader.read(sorted(surfaces), jobs=6, chunk=80)
    session = ResultSession(bot, None, None, None)
    rows = []
    for i, row in enumerate(cases):
        obs = row['obs']
        gold = refs[a.key(row)]
        session.index = indices[obs['service']]
        session.attach(obs['rows'], obs['visible'])
        item = dict(dialogue=row['dialogue'], count=len(gold), new=obs['service'] not in seen)
        evaluated = {}
        for seed in SEEDS:
            for arm in ARMS:
                goals = tuple(choices[str(seed)][arm][i])
                if goals not in evaluated:
                    result = assess(session, syntax[obs['utterance']], 'run', goals, gold)
                    evaluated[goals] = {k.removeprefix('run_'): v for k, v in result.items()}
                item[seed, arm] = evaluated[goals]
        rows.append(item)
    return summarize(rows)


if __name__ == '__main__':
    checks = json.loads((OUT/'frozen.json').read_text())
    assert checks['plan'] == a.sha((a.ROOT/'repeats.md').read_bytes())
    by_split = {}
    for name in SPLITS:
        raw = (OUT/(name+'.json')).read_bytes()
        assert a.sha(raw) == checks[name]
        by_split[name] = json.loads(raw)
    totals = {s: score(s, by_split[s]) for s in SPLITS}
    print(json.dumps(totals))
    (a.ROOT/'repeats.json').write_text(json.dumps(
        dict(hashes=checks, arms=ARMS, seeds=SEEDS, results=totals), indent=2)+'\n')
