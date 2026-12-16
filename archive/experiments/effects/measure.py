"""Score complete decisions, including actual tool execution and realized output."""
import json
import os
from pathlib import Path
import time

import numpy as np

from observations import load
from observed import test_rows, ROOT, PATH, sha
from experiments.e37_planning.export import publish
from wirevm.tools.effects import EffectIndex, lookup, ResultSession
from wirevm.toolvss import ToolChat


ARMS = ('named', 'effect', 'displaced')
METRICS = ('selected', 'axes', 'values', 'spoken', 'correct', 'wrong', 'unavailable', 'uncertified')


def parent():
    path = Path(os.getenv('EFFECT_PARENT', '../external-data/wirevm/e66/toolVSS-e66-e63.zip'))
    spec = json.loads((ROOT.parent/'e66_reactions/models.json').read_text())
    if sha(path.read_bytes()) != spec['e63']['sha256']:
        raise ValueError('the candidate changed')
    return ToolChat(path)


def truth(row):
    expected = set(row['requested'])
    bindings = {k: set() for k in expected}
    for k, vs in row['answer']:
        if k in bindings:
            bindings[k].update(vs)
    assert all(len(v) == 1 for v in bindings.values())
    return {k: next(iter(v)) for k, v in bindings.items()}


def compare(rows, metric, a, b):
    deltas = {}
    for row in rows:
        d = deltas.setdefault(row['dialogue'], [0, 0])
        d[0] += row[a+'_'+metric]-row[b+'_'+metric]
        d[1] += 1
    if not deltas:
        return None
    pairs = np.asarray(list(deltas.values()), dtype=np.int32)
    rng = np.random.default_rng(8417)
    draws = []
    for _ in range(100):
        sample = pairs[rng.integers(len(pairs), size=(100, len(pairs)))].sum(axis=1)
        draws.extend(sample[:, 0]/sample[:, 1])
    return [round(float(x), 6) for x in (pairs[:, 0].sum()/len(rows), *np.quantile(draws, [.025, .975]))]


def report(rows, arms=ARMS, treatment="effect", controls=("named", "displaced")):
    stats = {}
    for group, subset in [
        ('requests', [r for r in rows if r['count']]),
        ('new', [r for r in rows if r['count'] and r['new']]),
        ('seen', [r for r in rows if r['count'] and not r['new']]),
        ('multiple', [r for r in rows if r['count'] > 1]),
        ('negative', [r for r in rows if not r['count']])]:
        totals = {a: {k: sum(r[a+'_'+k] for r in subset) for k in METRICS} for a in arms}
        metrics = ('selected', 'spoken') if group == 'negative' else ('values', 'correct', 'wrong')
        pairs = {k+'_'+b: compare(subset, k, treatment, b)
                 for b in controls for k in metrics}
        stats[group] = dict(n=len(subset), dialogues=len({r['dialogue'] for r in subset}),
                            totals=totals, **{treatment+"_minus": pairs})
    return stats


def assess(session, sop, arm, chosen, gold):
    values = lookup(session.index.axes, session.records, session.facts, chosen)
    result, status = session.execute(sop, chosen)
    exact = bool(values) and values == gold
    if result:
        assert result['values'] == values and len(result['circuits']) == len(chosen)
        assert [step.type for step in session.calls] == [
            'tool.consult', 'tool.remind', 'tool.say', 'tool.halt']*len(chosen)
        assert len(result['sentences']) == len(chosen)
    outcomes = dict(selected=bool(chosen), axes=set(chosen) == set(gold),
                    values=exact, spoken=bool(result), correct=bool(result) and exact,
                    wrong=bool(result) and not exact, unavailable=status == 'unavailable',
                    uncertified=status == 'uncertified')
    return {arm+'_'+k: int(v) for k, v in outcomes.items()}


def main():
    raw = (PATH/'predictions.json').read_bytes()
    checks = json.loads((ROOT/'checks.json').read_text())
    assert sha(raw) == checks['sha256']
    predictions = json.loads(raw)
    fields = load('test')['schema']
    seen = set(load('train')['schema'])
    bot = parent()
    # Both projections feed the same isolated VM with an already selected set of axes.
    session = ResultSession(bot, None, None, None)
    indices = {k: EffectIndex(f) for k, f in fields.items()}
    ledger = []
    start = time.monotonic()
    for i, row in enumerate(test_rows()):
        o = row['obs']
        service = o['service']
        sop = bot.reader.known[o['utterance']]
        session.index = indices[service]
        session.attach(o['rows'], o['visible'])
        gold = truth(row)
        record = dict(dialogue=row['dialogue'], turn=row['turn'], count=len(gold), new=int(service not in seen))
        for arm in ARMS:
            chosen = predictions[arm][i]
            record.update(assess(session, sop, arm, chosen, gold))
        ledger.append(record)
        if i % 1500 == 0:
            print(i, round(time.monotonic()-start), flush=True)
    assert len(ledger) == checks['scored']
    header = tuple(ledger[0])
    stats = report(ledger)
    stats['manifest'] = publish('toolVSS/effects-v1', header, [tuple(r[k] for k in header) for r in ledger])
    (ROOT/'results.json').write_text(json.dumps(stats, indent=2, sort_keys=True)+'\n')
    print(stats['requests'], flush=True)


if __name__ == '__main__':
    main()
