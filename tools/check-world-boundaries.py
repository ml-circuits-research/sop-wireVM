"""Check declared reuse against every imported module, including unused worlds."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from wirevm.sop import parse


def check():
    home=ROOT/'schemas/worlds'
    index={r['destination']:r['sha256'] for r in csv.DictReader(
        (home/'MANIFEST.tsv').read_text().splitlines(),delimiter='\t') if r['destination'].endswith('/schema.sop')}
    files={p.relative_to(ROOT).as_posix():p for p in home.glob('*/schema.sop')}
    if files.keys()!=index.keys():raise ValueError('Review added or missing library worlds')
    concepts=defaultdict(set)
    for name,p in files.items():
        if sha256(p.read_bytes()).hexdigest()!=index[name]:raise ValueError('Unreviewed library change '+name)
        module,=[w for w in parse(p.read_text(),variables=True) if w.type=='core.module']
        if module.get('name')!=p.parent.name:raise ValueError(name)
        for key in module.all('exports'):concepts[key].add(module.get('name'))
    editor=ROOT/'worlds/editor'
    conflicts={}
    for row in parse((editor/'modules.sop').read_text()):
        for t in row.all('exports'):
            base=t.rsplit('.',1)[-1]
            if base in concepts:conflicts[t]=sorted(concepts[base])
    reviewed=json.loads((editor/'library-review.json').read_text())
    if conflicts!={k:v['modules'] for k,v in reviewed.items() if v['decision'].strip()}:
        raise ValueError('Review the overlap of editor and library exports '+str(conflicts))
    print(len(files),'library modules,',len(concepts),'export names,',len(conflicts),'reviewed overlaps')


if __name__=='__main__':check()
