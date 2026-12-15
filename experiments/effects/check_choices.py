"""Recompute the public clarification counts and paired intervals without the raw corpus."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
from score_clarify import ROOT, sha, summary
from streams import key, half

if __name__ == '__main__':
    spec = json.loads((ROOT/'clarification.json').read_text())
    assert sha((ROOT/'clarification.md').read_bytes()) == spec['hashes']['protocol']
    for name, result in spec['results'].items():
        domain = Path('dataset/toolVSS')/('choices-'+name+'-v1')
        base = Path(os.getenv('SOP_LLM_DATASET', '../sop-llm-dataset'))/domain
        manifest = (domain/'manifest.csv').read_bytes()
        assert sha(manifest) == result['manifest']
        assert gzip.decompress((base/'manifest.csv.gz').read_bytes()) == manifest
        rows = []
        for part in csv.DictReader(io.StringIO(manifest.decode())):
            raw = gzip.decompress((base/part['part']).read_bytes())
            assert sha(raw) == part['sha256_uncompressed']
            assert len(raw.splitlines()) == int(part['records'])+1 <= 1000
            for d in csv.DictReader(io.StringIO(raw.decode())):
                r = {k: v if k == 'dialogue' else int(v) for k, v in d.items()}
                assert half(r) and r['depth'] in (0,1,2)
                assert sum(r[k] for k in ('direct','wrong','unsolicited')) <= int(not r['depth'])
                assert r['recovered'] <= r['all_choices'] <= int(bool(r['depth']))
                rows.append(r)
        assert len(set(map(key, rows))) == len(rows)
        for group, subset in [('requests',[r for r in rows if r['count']]),
                              ('multiple',[r for r in rows if r['count']>1]),
                              ('empty',[r for r in rows if not r['count']])]:
            assert summary(subset) == result[group]
        print(name, len(rows), 'verified')
