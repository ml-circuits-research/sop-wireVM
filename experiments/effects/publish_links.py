"""Publish only numeric decisions indexed by dialogue and turn. Verify lossless replay."""
import csv
import gzip
import io
import json
import os
from pathlib import Path

from experiments.e37_planning.export import publish
from streams import ROOT, PATH, sha, key, half


def flatten(item, stem=''):
    if isinstance(item,dict):
        for k,v in item.items():
            yield from flatten(v,stem+'_'+k)
    elif isinstance(item,list):
        for n,v in enumerate(item):
            yield from flatten(v,stem+'_'+str(n))
    else:
        yield stem[1:],int(item) if isinstance(item,bool) else item


def ledger(label, rows):
    flat = [dict(flatten(row)) for row in rows]
    header = tuple(dict.fromkeys(k for r in flat for k in r))
    optional = {'normal_pair','normal_removed','quoted_pair','quoted_removed'} if label.startswith('literals-') else set()
    assert all(half(r) and set(header)-set(r) in (set(), optional) for r in flat)
    assert len(set(map(key,flat)))==len(flat)
    cells = [tuple(r.get(k,'') for k in header) for r in flat]
    name='toolVSS/'+label+'-v1'
    digest = publish(name,header,cells)
    folder = Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'/name
    manifest = gzip.decompress((folder/'manifest.csv.gz').read_bytes())
    assert digest==sha(manifest)
    verified = []
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        data = gzip.decompress((folder/part['part']).read_bytes())
        assert sha(data)==part['sha256_uncompressed']
        assert len(data.splitlines())==int(part['records'])+1<=1000
        table = csv.reader(io.StringIO(data.decode()))
        assert next(table)==list(header)
        verified.extend(table)
    assert verified==[[str(v) for v in row] for row in cells]
    return dict(rows=len(rows),manifest=digest)


if __name__=='__main__':
    for module, suffix in [('links','ledger'), ('positions','positions'), ('literals','literal')]:
        reference = json.loads((ROOT/(module+'.json')).read_text())
        for split in ('dev','test'):
            raw = (PATH/'links'/(split+'-'+suffix+'.json')).read_bytes()
            assert sha(raw)==reference['results'][split]['ledger' if module=='links' else 'sha256']
            print(module,split,ledger(module+'-'+split,json.loads(raw)))
