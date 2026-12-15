"""Where arm B of door_probe.py ties when it is wrong (main split, same-word questions, seed 0).

    python3 door_errors.py <sop-wireVM checkout> <sop-llm-dataset checkout>
"""
import json
import random
from collections import Counter

from door_probe import best, cases, fit, machine, panel


def kind(case, vm, to):
    turn = int(to.split('.')[0][1:]) // 2
    role = 'property nominal' if vm.wmem[to].all('dependent') else 'value nominal'
    if turn == case['gold_turn']:
        return 'the source turn, ' + role
    asked = 'my' if case['who'] == 'user' else 'your'
    owners = {d.lower() for w in vm.wmem.values() if w.id.startswith(f'u{2 * turn}.') for d in w.all('dependent')}
    return ('same owner, other field, ' if asked in owners else 'other owner, ') + role


rows = list(panel())
held = set(random.Random(20261215).sample(range(24), 8))
everything = list(cases(rows))
test = [c for c in everything if c['field'] in held and not c['synonym']]
seen = [c for c in everything if c['field'] not in held and (c['field'] + 7) % 24 not in held]
model, _ = fit(seen, 'B', 0)
tally = Counter()
for c in test:
    vm, gold = machine(c, 'B')
    (name, params), p, raw = best(model, vm)
    tally['tie goes to: ' + kind(c, vm, params['to'])] += 1
    tally['tie starts from the asked nominal'] += params['mention'] == gold['mention']
print(json.dumps(dict(questions=len(test), **dict(sorted(tally.items()))), indent=1))
