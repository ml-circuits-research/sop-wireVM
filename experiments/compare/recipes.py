"""Only declared contracts, verified programs and public recipes enter this comparison."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from itertools import groupby
import csv, gzip, io, json, re, os
from shared import DATA, WORK, fingerprint, episodes, batches_of_sessions, specification

HERE=Path(__file__).resolve().parent
DEST=WORK.parent/'compare'
EXTRA=DATA/'assistant/editor-capabilities-v1'
MODULES=('common','identity','implicit','knowledge','paired')
RESERVE=re.compile(r'\$(field\.hobby|kind\.group)(?![\w.-])')
def reserved(row):
    return RESERVE.findall(row['calls'])

def supplements(stamps,parts=('train','dev')):
    for part in MODULES[1:]:
        root=EXTRA/part
        manifest=(root/'manifest.csv').read_bytes()
        report=json.loads((Path('tools/capabilities')/(part+'.json')).read_text())
        assert sha256(manifest).hexdigest()==report['manifest']
        for m in csv.DictReader(io.StringIO(manifest.decode())):
            assert [m['schema'],m['menu']]==stamps
            if m['split'] not in parts:continue
            raw=gzip.decompress((root/m['path']).read_bytes())
            assert sha256(raw).hexdigest()==m['sha256'] and raw.count(b'\n')==int(m['rows'])+1
            for _,group in groupby(csv.DictReader(io.StringIO(raw.decode())),key=lambda r:r['session']):
                yield [dict(r,module=part,source=part) for r in group]

def batches(arm,stamps,counts):
    def common():
        for g in episodes():
            omit=any(map(reserved,g))
            for r in g:
                if r['example']!='context':counts[r['split']+('.held' if omit else '.included')]+=1
            if not omit:yield g
    yield from batches_of_sessions(common())
    if arm!='baseline':
        batch=[]
        size=0
        for g in supplements(stamps):
            assert not any(map(reserved,g))
            batch.append(g)
            size+=len(g)
            if size>=256:
                yield batch
                batch=[]
                size=0
        if batch:yield batch

def provenance(arm):
    specification()
    h=sha256()
    paths=['experiments/compare/encode.mjs','experiments/compare/recipes.py','experiments/compare/prepare.py',
           'experiments/schema_tools/*.mjs','browser/*.mjs','worlds/knowledge/build.json',
           'worlds/frames/*.*','schemas/tools/*/*.sop','schemas/worlds/*/*.sop','tools/capabilities/*.json']
    if arm=='symbols':paths.append('experiments/compare/symbols.mjs')
    for pattern in paths:
        for p in sorted(Path('.').glob(pattern)):
            h.update(str(p).encode()+b'\0'+sha256(p.read_bytes()).digest())
    return dict(arm=arm,dataset=fingerprint(),revision='751f0205a11a2fba9f7fc42aaa3b91cec4ad4a8f',
                implementation=h.hexdigest(),holdout=RESERVE.pattern)
