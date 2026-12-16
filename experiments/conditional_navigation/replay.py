"""Freeze projections before tool access. Require committed answers at every leaf."""
from collections import Counter
import json
import numpy as np
import os
from pathlib import Path

from streams import sha
from linked_live import make, ARCHIVE, RESULT
from wirevm.tools.clarification import narrow, path
from wirevm.tools.dialogue import assertion
from wirevm.tools.pair_choice import select

HERE = Path(__file__).parent
OUT = Path(os.environ['ND'])


def project(s, index, facts, text):
    s.bot.reset()
    sop, = s.bot.reader.read([text])
    return sop, tuple(index.project(sop, facts, s.vocabulary, s.model)) if sop else ()


def action(axes, observations, goals, weights):
    if weights is not None:
        return select(weights, axes, observations, goals)
    tree = path(axes, observations, goals, axes, budget=1)
    return None if tree is None else tree.field


def run(s, index, facts, records, sop, goals, weights):
    s.index = index
    axes = index.axes
    first, second = (dict(record) for record in records)
    observed = (first, second)
    field = action(axes, observed, goals, weights)
    result = dict(field=field, values=[], failure='')
    if field is None:
        return dict(result, failure='no_route')
    if field and (field in goals or not first.get(field) or not second.get(field)
                  or first[field]==second[field]):
        return dict(result, failure='invalid_move')
    branches = [((field,r[field]),) for r in observed] if field else [()]
    for step in branches:
        s.bot.reset()
        s.attach(observed, narrow(facts, step))
        answer, why = s.execute(sop, goals, commit=True)
        if not answer:
            assert not s.bot.history and not s.calls
            result['failure'] = why
            continue
        assert answer['grounded'] and s.bot.index == 2 and s.bot.evidence == (s.source, tuple(goals))
        assert len(answer['circuits']) == len(goals) and len(s.calls)==4*len(goals)
        result['values'].append(answer['values'])
    return result


def grade(r, rows, target):
    expected = [{k:row[k] for k in target} for row in rows]
    must_ask = expected[0]!=expected[1]
    asked = bool(r['field'])
    allowed = r['field'] not in target
    gold = expected if asked else [expected[0]]
    exact = not r['failure'] and allowed and (asked or not must_ask) and r['values']==gold
    return dict(correct=exact, efficient=exact and asked==must_ask,
                redundant=asked and not must_ask, missed=not asked and must_ask,
                circular=not allowed,
                mismatch=bool(r['values']) and not exact and not r['failure'],
                refused=bool(r['failure']))


def paired(rows):
    return dict(n=len(rows), **{m:sum(r[m] for r in rows) for m in
                ('projected','correct','efficient','redundant','missed','circular','mismatch','refused')},
                blocked=sum(r['projected'] and not r['efficient'] for r in rows))


def combine(parts):
    return {m:(all if m in ('projected','correct','efficient') else any)(r[m] for r in parts)
            for m in parts[0]}


def summarize(groups):
    return dict(original=paired([g[0] for g in groups]),
                both=paired([combine(g) for g in groups if len(g)==2]))


def main(split, weights):
    raw = (OUT/(split+'.json')).read_bytes()
    frozen = json.loads((HERE/'worlds.json').read_text())
    assert sha(raw)==frozen[split]['sha256']
    assert sha((HERE/'protocol.md').read_bytes())==frozen['protocol']
    groups = json.loads(raw)
    s, maps, _ = make(split, quote=True)
    predictions = [[project(s, maps[g['service']], g['facts'], q['text']) for q in g['questions']]
                   for g in groups]
    digest = sha(json.dumps(predictions).encode())
    print(split, 'frozen projections', digest, flush=True)
    surfaces = set()
    for g,preds in zip(groups,predictions,strict=True):
        for q,(_,goals) in zip(g['questions'],preds,strict=True):
            for row in g['records']:
                surfaces.update(assertion(row[k]) for k in set(q['target']).union(goals) if row.get(k))
    s.bot.reader.read(sorted(surfaces),jobs=6,chunk=80)
    arms, led = {}, []
    for name, model in (('planner',None),('learned',weights)):
        for supplied in (False,True):
            arm = name+('_supplied' if supplied else '_text')
            grades, failures = [], Counter()
            for g, preds in zip(groups,predictions,strict=True):
                pair = []
                for q,(sop,pred) in zip(g['questions'], preds,strict=True):
                    goals = tuple(q['target']) if supplied else pred
                    actions = []
                    for other in (1,2):
                        ordered = [g['records'][0], g['records'][other]]
                        for reverse in (False,True):
                            rows = ordered[::-1] if reverse else ordered
                            r = run(s, maps[g['service']], g['facts'], rows, sop, goals, model)
                            grade_one = grade(r, rows, q['target'])
                            actions.append(grade_one)
                            if r['failure']:
                                failures[r['failure']]+=1
                            led.append([*g['questions'][0]['key'], *q['key'], g['service'], arm,
                                        other, int(reverse), ' '.join(q['target']), ' '.join(goals),
                                        r['field'], r['failure'], len(r['values']),
                                        sha(json.dumps(r['values'],sort_keys=True).encode()),
                                        *map(int,grade_one.values())])
                    pair.append(dict(combine(actions),projected=set(goals)==set(q['target'])))
                grades.append(pair)
            arms[arm] = dict(all=summarize(grades), failures_by_presentation=failures,
                             new_schema=summarize([p for p,g in zip(grades,groups) if g['new']]))
            print(split,arm,arms[arm]['all'],flush=True)
    raw = json.dumps(led).encode()
    (OUT/(split+'-ledger.json')).write_bytes(raw)
    return dict(arms=arms, predictions=digest, ledger=sha(raw))


if __name__ == '__main__':
    assert sha(ARCHIVE.read_bytes())==json.loads(RESULT.read_text())['sha256']
    model = OUT/'choice.npz'
    assert sha(model.read_bytes())==json.loads((HERE/'fit.json').read_text())['sha256']
    with np.load(model,allow_pickle=False) as f:
        report = {split:main(split,dict(f)) for split in ('dev','test')}
    (HERE/'results.json').write_text(json.dumps(report,indent=2)+'\n')
