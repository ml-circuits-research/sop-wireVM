"""Verify the complete paired report using only the released numeric ledger."""
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path

from score import HERE, report, ARMS


def main():
    domain = 'dataset/toolVSS/discourse-v1'
    base = Path(os.getenv('SOP_LLM_DATASET', '../sop-llm-dataset'))/domain
    result = json.loads((HERE/'results.json').read_text())
    manifest = (Path(domain)/'manifest.csv').read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == result.pop('manifest')
    assert gzip.decompress((base/'manifest.csv.gz').read_bytes()) == manifest
    rows, keys = [], set()
    for entry in csv.DictReader(io.StringIO(manifest.decode())):
        raw = gzip.decompress((base/entry['part']).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == entry['sha256_uncompressed']
        assert len(raw.splitlines()) == int(entry['records'])+1 <= 1000
        for row in csv.DictReader(io.StringIO(raw.decode())):
            d, t = row.pop('dialogue'), int(row.pop('turn'))
            assert (d, t) not in keys
            keys.add((d, t))
            item = dict(dialogue=d, turn=t, recent={}, history={})
            for k, value in row.items():
                assert value in ('0', '1')
                prefix, _, field = k.partition('_')
                if prefix in ARMS:
                    item[prefix][field] = bool(int(value))
                else:
                    item[k] = bool(int(value))
            for arm in ARMS:
                a = item[arm]
                assert a['method_possible'] == (a['possible'] and a['method'])
                if item['positive']:
                    assert not (a['exact'] or a['latest']) or a['method_possible']
                else:
                    assert a['exact'] != a['active']
            rows.append(item)
    assert result == report(rows)
    print(len(rows), 'unique rows checked. Reproduced all scores and paired intervals.')


if __name__ == '__main__':
    main()
