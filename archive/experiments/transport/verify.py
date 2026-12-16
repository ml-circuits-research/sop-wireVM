"""Check compressed decision ledgers and reproduce all paired contrasts."""
import csv
import gzip
import io
import json
import os
from pathlib import Path

from measure import ARMS, ROOT, report
from source import sha


def records(name):
    loc = Path('dataset/toolVSS')/('transport-'+name+'-v1')
    dataset = Path(os.getenv('SOP_LLM_DATASET', '../sop-llm-dataset'))/loc
    manifest = (loc/'manifest.csv').read_bytes()
    assert gzip.decompress((dataset/'manifest.csv.gz').read_bytes()) == manifest
    seen, rows = set(), []
    for item in csv.DictReader(io.StringIO(manifest.decode())):
        data = gzip.decompress((dataset/item['part']).read_bytes())
        assert sha(data) == item['sha256_uncompressed']
        assert len(data.splitlines()) == 1+int(item['records']) <= 1000
        for row in csv.DictReader(io.StringIO(data.decode())):
            key = row.pop('dialogue'), int(row.pop('turn'))
            assert key not in seen
            seen.add(key)
            record = dict(dialogue=key[0], turn=key[1], **{arm: {} for arm in ARMS})
            for k, val in row.items():
                assert val in ('0', '1')
                prefix, _, field = k.partition('_')
                if prefix in ARMS:
                    record[prefix][field] = bool(int(val))
                else:
                    record[k] = bool(int(val))
            for arm in ARMS:
                a = record[arm]
                assert not a['transported'] or a['active']
                assert not record['original']['possible'] or a['possible']
                if record['positive']:
                    assert not a['exact'] or (a['possible'] and a['method'])
                else:
                    assert a['exact'] != a['active']
            rows.append(record)
    return rows, sha(manifest)


if __name__ == '__main__':
    for population in ('dev', 'test'):
        rows, digest = records(population)
        measured = report(rows)
        measured['manifest'] = digest
        assert measured == json.loads((ROOT/(population+'.json')).read_text())
        print(population, len(rows), 'decisions and all paired estimates verified', flush=True)
