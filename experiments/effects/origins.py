"""Post-score audit of the next recorded observation. No predictor here."""
from collections import Counter
import json

from source import files
from streams import ROOT, PATH, key, sha


def study(split):
    report = json.loads((ROOT/'literals.json').read_text())['results'][split]
    raw = (PATH/'links'/(split+'-literal.json')).read_bytes()
    assert sha(raw) == report['sha256']
    outcomes = {key(r):r['quoted'] for r in json.loads(raw)}
    counts = {k:Counter() for k in ('all','operation','new_result')}
    for _, path, dialogs in files((split,)):
        if path == 'schema.json':
            continue
        for d in dialogs:
            for i,t in enumerate(d['turns']):
                k = (d['dialogue_id'],i)
                if k not in outcomes:
                    continue
                value = outcomes.pop(k)
                next_frames = d['turns'][i+1]['frames']
                counts['all'][value] += 1
                if any(f.get('service_call') for f in next_frames):
                    counts['operation'][value] += 1
                if any(f.get('service_results') for f in next_frames):
                    counts['new_result'][value] += 1
    assert not outcomes
    return counts


if __name__ == '__main__':
    summary = {s:study(s) for s in ('dev','test')}
    print(summary)
    (ROOT/'origins.json').write_text(json.dumps(summary,indent=2)+'\n')
