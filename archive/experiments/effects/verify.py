"""Verify all numeric results from the two repositories, without an SGD download."""
import csv
import gzip
import io
import json
import os
from pathlib import Path

from measure import report, METRICS, ARMS
from score_automatic import ARMS as AUTO, COMPARISONS, automatic_report
from streams import ROOT, sha, half, key


def ledger(name, report_name, arms):
    domain = Path('dataset/toolVSS')/name
    base = Path(os.getenv('SOP_LLM_DATASET', '../sop-llm-dataset'))/domain
    results = json.loads((ROOT/report_name).read_text())
    manifest = (domain/'manifest.csv').read_bytes()
    assert sha(manifest) == results.pop('manifest')
    assert gzip.decompress((base/'manifest.csv.gz').read_bytes()) == manifest
    rows, seen = [], set()
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        raw = gzip.decompress((base/part['part']).read_bytes())
        assert sha(raw) == part['sha256_uncompressed']
        assert len(raw.splitlines()) == int(part['records'])+1 <= 1000
        for d in csv.DictReader(io.StringIO(raw.decode())):
            row = {k: v if k == 'dialogue' else int(v) for k, v in d.items()}
            assert half(row) and key(row) not in seen and row['count'] >= 0
            seen.add(key(row))
            for arm in arms:
                m = {k: row[arm+'_'+k] for k in METRICS}
                assert set(m.values()) <= {0, 1}
                assert m['spoken'] == m['correct']+m['wrong']
                assert m['correct'] <= m['values'] <= m['axes']
                assert m['spoken']+m['unavailable']+m['uncertified'] <= m['selected']
                assert not m['values'] or row['count']
                if arm == 'supplied':
                    assert m['axes'] and bool(row['count']) == bool(m['selected'])
            rows.append(row)
    return results, rows


if __name__ == '__main__':
    for split in ('dev', 'test', 'prior'):
        if split == 'prior':
            result, rows = ledger('effects-v1', 'results.json', ARMS)
            assert report(rows) == result
        else:
            result, rows = ledger('effects-'+split+'-auto-v1', split+'-results.json', AUTO)
            assert automatic_report(rows) == result
            for suffix, names in COMPARISONS.items():
                stem = split+suffix
                paired, extra = ledger('effects-'+stem+'-auto-v1', stem+'-results.json', names)
                assert automatic_report(extra, names) == paired
                for original, repeated in zip(rows, extra, strict=True):
                    assert all(original[k] == v for k, v in repeated.items() if not k.startswith(names[1]+'_'))
                print(stem, len(extra), 'comparisons matched the frozen control')
        print(split, len(rows), 'unique rows and all paired statistics verified', flush=True)
