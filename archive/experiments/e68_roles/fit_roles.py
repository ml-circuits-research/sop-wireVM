"""Recover the source arguments of every retained E67 training occurrence."""
import csv,gzip,hashlib,json,os,io
from collections import Counter,defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import argument_roles as ar,event_questions as eq
from experiments.e37_planning.export import publish
from triples import WORK as CACHE,ROOT as PREVIOUS

ROOT=Path(__file__).resolve().parent


def scan(i):
    selected=positions[i]
    result=[]
    with gzip.open(CACHE/f'scale-soda-{i:04}.csv.gz','rt') as f:
        for uid,j,n,detail,single,q,h,g,text,new in csv.reader(f):
            rows=selected.get((uid,j,n))
            if not rows:
                continue
            wires=parse(multiline(g))
            event=eq.event(wires)
            signature=ar.structure(wires,event['clause'])
            for key,label,digest in rows:
                assert key in event['features'] and q==label and digest==hashlib.sha256(text.encode()).hexdigest()
                result.append([i,uid,j,n,digest,key,q,signature])
    return result


def source():
    name='toolVSS/soda-continuations-v1'
    base=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'/name
    manifest=gzip.decompress((base/'manifest.csv.gz').read_bytes())
    assert hashlib.sha256(manifest).hexdigest()==json.loads((PREVIOUS/'fit.json').read_text())['manifest']
    groups=defaultdict(lambda:defaultdict(list))
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        raw=gzip.decompress((base/part['part']).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==part['sha256_uncompressed']
        for r in csv.DictReader(io.StringIO(raw.decode())):
            groups[int(r['module'])][r['uid'],r['turn'],r['question_index']].append(
                [r['event'],r['question'],r['normalized_input_sha256']])
    return groups


def fit(rows):
    assert len(rows)==json.loads((PREVIOUS/'fit.json').read_text())['rows']
    table=json.loads((PREVIOUS/'table.json').read_text())
    seen=defaultdict(list)
    for i,uid,j,n,digest,k,q,signature in rows:
        seen[k,q,signature].append([uid,digest])
    supported=defaultdict(dict)
    for (k,q,sig),cases in sorted(seen.items()):
        n=min(len(set(x[0] for x in cases)),len(set(x[1] for x in cases)))
        if n>=2:
            supported[k,q][sig]=n
    roles={k:{r['question']:supported[k,r['question']] for r in items if supported[k,r['question']]}
           for k,items in table['events'].items()}
    roles={k:d for k,d in roles.items() if d}
    unique=sorted({(i,uid,j,n,sig) for i,uid,j,n,digest,k,q,sig in rows})
    manifest=publish('toolVSS/soda-continuation-roles-v1',
                     ['module','uid','turn','question_index','structure'],unique)
    info=dict(rows=len(rows),positions=len(unique),manifest=manifest,keys=len(roles),associations=sum(len(x) for x in roles.values()),
              structures=sum(len(t) for qs in roles.values() for t in qs.values()))
    print(info)
    (ROOT/'roles.json').write_text(json.dumps(roles,sort_keys=True,indent=1)+'\n')
    (ROOT/'fit.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    positions=source()
    with ProcessPoolExecutor(10) as p:
        rows=[r for batch in p.map(scan,range(120)) for r in batch]
    fit(rows)
