"""Post-score audit only. Can an observer recover intent even after seeing the reply?"""
import json
from source import files, text
from streams import ROOT, read, half, key
from score_automatic import predictions, reference
from wirevm.tools.effects import new_coordinates


def study(name):
    sealed = predictions(name)
    data, _, _ = read(name)
    scored = [r for r in data['rows'] if half(r)]
    assert sealed['keys'] == [list(key(r)) for r in scored]
    _, refs = reference(name)
    observed = {}
    for _, path, dialogs in files((name,)):
        if path == 'schema.json':
            continue
        for d in dialogs:
            for i, t in enumerate(d['turns']):
                if (d['dialogue_id'], i) in refs:
                    observed[d['dialogue_id'], i] = text(d['turns'][i+1])
    stats = {}
    for r in scored:
        o = r['obs']
        answer = set(refs[key(r)])
        inferred = new_coordinates(o, data['schema'][o['service']], observed[key(r)])
        group = ('empty', 'single', 'multiple')[min(2, len(answer))]
        counts = stats.setdefault(group, dict(total=0, exact=0, omitted=0, added=0, no_signal=0))
        counts['total'] += 1
        counts['exact'] += answer == inferred
        counts['omitted'] += bool(answer-inferred)
        counts['added'] += bool(inferred-answer)
        counts['no_signal'] += not inferred
    return stats


if __name__ == '__main__':
    results = {s: study(s) for s in ('dev', 'test')}
    (ROOT/'signal.json').write_text(json.dumps(results, indent=2)+'\n')
    print(results)
