"""Before choosing an intervention, bound improvement at fixed methods, timing and sources."""
from collections import Counter
from itertools import groupby
from pathlib import Path
import json
from transition_scores import ARMS,HEAD,HERE as PARENT,q,rows_from

HERE = Path(__file__).resolve().parent
COLUMNS = ('dialogue','turn','wrong','omissions','replacements','extra','absent')


def headroom(split):
    data = q.load(PARENT/'results.json')[split]
    steps = rows_from('joint-transition-'+split,data['manifest'],HEAD)
    audit = q.load(PARENT/'coverage.json')[split]
    errors = {(r['dialogue'],r['turn']):r for r in rows_from('joint-coverage-'+split,audit['manifest'],COLUMNS)}
    report = {}
    for j,arm in enumerate(ARMS):
        marginals = Counter()
        costs = Counter()
        for name,group in groupby(steps,lambda r:r['dialogue']):
            steps_needed = 0
            blocked = False
            for r in group:
                idx = r[arm+'_index']
                if not r['target'] and idx<2:
                    continue
                if r[arm+'_method']:
                    if r['target']==idx:
                        continue
                    src = errors[name,r['turn']]
                    if src['absent']==0:
                        steps_needed += src['wrong']
                        marginals['recoverable_calls'] += 1
                        for key in ('omissions','replacements','extra'):
                            marginals[key] += src[key]
                        continue
                blocked = True
            if not blocked:
                costs[steps_needed] += 1
        assert costs[0]==data['complete']['totals'][j]
        report[arm] = dict(current=costs[0],maximum=sum(costs.values()),edits=costs,counts=marginals)
    return report


if __name__=='__main__':
    results = {split:headroom(split) for split in ('dev','test')}
    (HERE/'headroom.json').write_text(json.dumps(results,indent=2)+'\n')
    print(results)
