"""Package only the checked modules. Keep the trained v1 mixture unchanged."""
import csv
import gzip
import json
import os
from pathlib import Path
from zipfile import ZipFile

from descriptions import WORK, ROOT
from experiments.e37_planning.export import publish
from wirevm.importers.wordnet import PACK


def package():
    records = {}
    labels = {'bindings':'bindings-v1', 'evidence':'class-evidence-v1'}
    target = Path(os.environ.get('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset/toolVSS'
    counts = json.loads((ROOT/'replay.json').read_text())['counts']
    for file, name in labels.items():
        with (WORK/(file+'.csv')).open() as f:
            header,*rows = csv.reader(f)
        if file=='bindings':
            assert len(rows)==counts['schema_checked']==counts['replayed']==2*counts['changed_pairs']
        else:
            assert len(rows)==json.loads((ROOT/'descriptions.json').read_text())['matched']
        records[name]=publish('toolVSS/'+name,header,rows)
        restored=[]
        for path in sorted((target/name).glob('part-*.csv.gz')):
            with gzip.open(path,'rt') as f:
                fmt,*items=csv.reader(f)
            assert header==fmt
            restored.extend(items)
        assert rows==restored
    with ZipFile(PACK) as z:
        for filename in ('LICENSE','SOURCE.txt'):
            with (target/('wordnet31-'+filename+'.gz')).open('wb') as out:
                out.write(gzip.compress(z.read(filename),mtime=0))
    (ROOT/'manifests.json').write_text(json.dumps(records,indent=2)+'\n')
    print(records)


if __name__=='__main__':
    package()
