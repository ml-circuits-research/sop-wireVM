"""Upper bound on combining existing proposals. There is no trained chooser."""
from collections import Counter
import json

from sample import PATH, choose, ENGINES
from prefixes import HERE, sha, timeline


def main():
    info = json.loads((HERE/'sample-frozen.json').read_text())
    views = {}
    for engine in ENGINES:
        raw = (PATH/(engine+'.json')).read_bytes()
        assert sha(raw) == info['readers'][engine]['decisions']
        views[engine] = {(d, i): proposal for d, i, move, proposal in json.loads(raw)}
    results = {}
    for primary in ('brainvss', 'rvss'):
        metrics = Counter()
        secondary = 'spacy-direct'
        for name, turns in choose()[1]:
            for i, _, _, old in timeline(turns):
                if not old:
                    continue
                a, b = views[primary][name, i], views[secondary][name, i]
                recorded = turns[i+1][1]
                ref = [list(recorded[0]), recorded[1]] if recorded and recorded[0][0] == old[0] else None
                metrics['steps'] += 1
                if ref:
                    metrics['local'] += 1
                    metrics['both_exact' if a == b == ref else 'primary_only' if a == ref else
                            'direct_only' if b == ref else 'neither_exact'] += 1
                if a and a != ref:
                    metrics['wrong_primary'] += 1
                    if a == b:
                        metrics['same_wrong'] += 1
                if b and b != ref:
                    metrics['wrong_direct'] += 1
        results[primary] = metrics
    (HERE/'complement.json').write_text(json.dumps(results, indent=2)+'\n')
    print(results)


if __name__ == '__main__':
    main()
