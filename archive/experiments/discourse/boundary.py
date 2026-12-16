"""After scoring, determine missing support under successively stronger oracles.

All alternatives get the reference role assignment for free. These are
availability ceilings on the original decisions. They never choose a move.
"""
import json
from collections import Counter

from data import readings, replay, split
from score import load
from source import HERE, CACHE, text
from wirevm.tools.discourse import configuration, surface


def check():
    meta, _ = load('history')
    raw, dialogs = split('test')
    syntax = readings('test', raw, dialogs)
    _, lex, schema = configuration(meta, raw)
    index = {c.name: c for c in schema}
    ledger = {(r['dialogue'], r['turn']): r for r in json.loads((CACHE/'ledger.json').read_text())}
    counts = Counter()
    for d in dialogs:
        disclosed, assigned, previous, passages = set(), set(), set(), []
        for events, goal, _ in replay(d, syntax, lex):
            i = events[-1].step
            ask, answer = d['turns'][i:i+2]
            passages.append(' '+' '.join(surface(text(ask)))+' ')
            for f in ask['frames']:
                for a in f['actions']:
                    disclosed.update(a['canonical_values'])
                for values in f['state']['slot_values'].values():
                    assigned.update(values)
            row = ledger[d['dialogue_id'], i]
            assert bool(goal) == row['positive']
            if goal and not row['history']['possible']:
                method, args = goal
                required = set(index[method].required)
                allowed = required | set(index[method].optional)
                available = {l.value for e in events for l in e.links}
                if not required <= dict(args).keys() <= allowed:
                    counts['outside_contract'] += 1
                else:
                    missing = {v for k, v in args if v not in available}
                    tests = (
                        ('another_role', not missing),
                        ('copy_user_span', all(any(' '+' '.join(surface(v))+' ' in p
                                                  for p in passages) for v in missing)),
                    )
                    missing = {v for v in missing if not any(
                        ' '+' '.join(surface(v))+' ' in p for p in passages)}
                    for key, possible in tests+(
                            ('earlier_unshown_rows', missing <= previous),
                            ('annotated_user_acts', missing <= previous | disclosed),
                            ('annotated_user_state', missing <= previous | disclosed | assigned),
                            ('still_missing', True)):
                        if possible:
                            counts[key] += 1
                            break
            for f in answer['frames']:
                for result in f.get('service_results', ()):
                    previous.update(result.values())
    expected = json.loads((HERE/'results.json').read_text())['impossible']['n']
    assert counts.total() == expected
    print(counts)
    (HERE/'boundary.json').write_text(json.dumps(dict(counts), sort_keys=True, indent=2)+'\n')


if __name__ == '__main__':
    check()
