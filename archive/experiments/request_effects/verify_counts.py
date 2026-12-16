"""Verify paired core counts using only the public compressed CSVs. No model or corpus."""
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path

HERE = Path(__file__).parent
DATA = Path(os.environ.get('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset/toolVSS'


def rows(name):
    folder = DATA/name
    manifest = gzip.decompress((folder/'manifest.csv.gz').read_bytes())
    assert manifest==(HERE.parents[1]/'dataset/toolVSS'/name/'manifest.csv').read_bytes()
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        data = gzip.decompress((folder/part['part']).read_bytes())
        assert hashlib.sha256(data).hexdigest()==part['sha256_uncompressed']
        assert len(data.splitlines())==int(part['records'])+1<=1000
        yield from csv.DictReader(io.StringIO(data.decode()))


def check(split):
    a,b = (rows(f'request-{method}-{split}-v1') for method in ('effects','direction'))
    lines = []
    for x,y in zip(a,b,strict=True):
        assert all(x[k]==y[k] for k in ('dialogue','turn','service'))
        lines.append(dict(x,**y))
    report = json.loads((HERE/'direction-results.json').read_text())['results'][split]
    for group in ('requests','idle','multiple','unseen','typed','remaining'):
        selected = [x for x in lines if {
            'requests':bool(x['target']), 'idle':not x['target'],
            'multiple':len(x['target'].split())>1,
            'unseen':x['target'] and int(x['new_schema']),
            'typed':x['target'] and int(x['typed']),
            'remaining':x['target'] and not int(x['typed'])
        }[group]]
        assert len(selected)==report[group]['n']
        for arm in ('prior','equivalent','direction'):
            for i in range(5):
                prefix = f'{arm}_{i}_'
                correct = sum(int(r[prefix+'correct']) for r in selected)
                spoken = sum(int(r[prefix+'spoken']) for r in selected)
                if group=='idle':
                    assert not correct
                    assert spoken==report[group]['spoken']['counts'][arm][i]
                else:
                    assert correct==report[group]['correct']['counts'][arm][i]
                    assert spoken-correct==report[group]['wrong']['counts'][arm][i]
                    assert sum(int(r[prefix+'subset']) for r in selected)==report[group]['partial']['counts'][arm][i]
                    exact = sum(set(r['target'].split())==set(r[prefix+'fields'].split()) for r in selected)
                    assert exact==report[group]['axes']['counts'][arm][i]
    print(split,len(lines),'positions verified')


if __name__=='__main__':
    for method,field,meta in [('effects','added','fit.json'),('direction','question','direction-fit.json')]:
        values = list(rows(f'request-{method}-train-v1'))
        fit = json.loads((HERE/meta).read_text())
        assert len(values)==fit['changed']
        total = sum(len(set(x[field].split())|set(x.get('reused','').split())) for x in values)
        assert total==(fit['changes']['removed'] if method=='direction' else sum(fit['changes'].values()))
        print(method,total,'training edits verified')
    for split in ('dev','test'):
        check(split)
