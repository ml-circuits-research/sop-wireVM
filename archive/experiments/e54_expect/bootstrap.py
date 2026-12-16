"""Paired percentile bootstrap. Reuse the frozen E54 prediction trace without scoring again."""
import csv
import gzip
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from build_table import ROOT, STAGE
from verify import BASE, rows, sides
from wirevm.tools.expectations import literal

DOMAIN = 'toolVSS/expect-predictions-v1'
RESULT = ROOT/'stage3-bootstrap.json'


def paired(clusters, names, seed, draws=20000):
    # A row is [eligible, hits - baseline hits, ...] for one whole dialogue.
    counts = Counter(tuple(v) for v in clusters)
    vectors = np.array(sorted(counts), dtype=np.int64)
    n = sum(counts.values())
    freq = np.array([counts[v] for v in sorted(counts)])
    assert vectors.shape[1] == len(names)+1 and np.all(abs(vectors[:, 1:]) <= vectors[:, :1])
    totals = freq @ vectors
    rng = np.random.default_rng(seed)
    samples = rng.multinomial(n, freq/n, size=draws) @ vectors
    valid = bool(totals[0] and (samples[:, 0] > 0).all())
    report = dict(seed=seed, draws=draws, conversations=n, eligible=int(totals[0]),
                  method='paired conversation percentile 95%', endpoints={})
    for col, name in enumerate(names, 1):
        bounds = np.percentile(100*samples[:, col]/samples[:, 0], [2.5, 97.5]).tolist() if valid else None
        report['endpoints'][name] = dict(difference=int(totals[col]),
            gain_pp=float(100*totals[col]/totals[0]) if totals[0] else None, ci95_pp=bounds,
            passed=bool(bounds and bounds[0] > 0))
    report['passed'] = any(v['passed'] for v in report['endpoints'].values())
    return report


def published(domain, sha):
    manifest = gzip.decompress((BASE/domain/'manifest.csv.gz').read_bytes())
    assert manifest == (Path('dataset')/domain/'manifest.csv').read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == sha
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        raw = gzip.decompress((BASE/domain/part['part']).read_bytes())
        assert raw.count(b'\n') == int(part['records'])+1 <= 1000
        assert hashlib.sha256(raw).hexdigest() == part['sha256_uncompressed']
        yield from csv.DictReader(io.StringIO(raw.decode()))


def run(export=False):
    if export:
        from experiments.e37_planning.export import publish
        with gzip.open(STAGE/'predictions.csv.gz', 'rt') as f:
            reader = csv.reader(f)
            sha = publish(DOMAIN, next(reader), list(reader))
    else:
        sha = json.loads(RESULT.read_text())['manifest_sha256']
    frozen = json.loads((ROOT/'stage3.json').read_text())
    lookup = list(sides())
    trace = hashlib.sha256()
    groups = defaultdict(lambda: [0, 0, 0])
    scores = Counter()
    for row, pred in zip((r for r in rows('test') if r['usable']=='1'), published(DOMAIN, sha), strict=True):
        assert all(row[k] == pred[k] for k in ('module','uid','head_id'))
        values = list(pred.values())
        values[2] = int(values[2])
        trace.update(json.dumps(values, separators=(',',':')).encode()+b'\n')
        gold = row['relation']
        target = literal(lookup[int(row['tail_id'])][0])
        assert target
        a, b = pred['top_relation'] == gold, frozen['global_relation'] == gold
        c, d = target in values[6:], target in frozen['global_tails']
        scores.update(events=1, relation=a, global_relation=b, tail=c, global_tail=d)
        v = groups[row['uid']]
        v[0] += 1
        v[1] += a-b
        v[2] += c-d
    assert trace.hexdigest() == frozen['prediction_sha256']
    assert all(frozen['scores']['all'][k] == v for k, v in scores.items())
    result = paired(groups.values(), ('relation', 'tail'), 540003)
    result.update(retrospective=True, manifest_sha256=sha, prediction_sha256=trace.hexdigest())
    if RESULT.exists():
        assert json.loads(RESULT.read_text()) == result
    else:
        RESULT.write_text(json.dumps(result, indent=2)+'\n')
    print(result)


if __name__ == '__main__':
    run('--export' in sys.argv)
