"""Generate one independent seed for each axis and replay without loading any policy."""
import csv,gzip,hashlib,io,json,subprocess
from pathlib import Path
from transfer import paired,start
from recipes import DATA,DEST,fingerprint
from wirevm.reading import Readings

out=DATA/'assistant/editor-confirmation-v1'
def dump(rows):
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    assert len(buf.getvalue().splitlines())<=1000
    return buf.getvalue().encode()
def names(d):
    return set(d['labels'])|{d['user'],d['assistant']}
def build():
    old=set().union(*(names(g) for g in paired()))
    groups=[]
    seeds={}
    for axis in ('selection','user','assistant'):
        seed=int(hashlib.sha256(('wirevm-confirmation-v1/'+axis).encode()).hexdigest()[:8],16)
        seeds[axis]=seed
        fresh=[g for g in paired(seed,old) if g['axis']==axis]
        assert len(fresh)==80 and not any(names(g)&old for g in fresh)
        old.update(set().union(*(names(g) for g in fresh)))
        groups+=fresh
    texts=sorted(set(t for g in groups for t in g['texts']))
    syntax=dict(zip(texts,Readings('rvss').read(texts,jobs=4),strict=True))
    rows=[]
    for g in groups:
        g.update(initial_world=start(g).dump(),syntax=[syntax[t] for t in g['texts']])
        # The row is one paired session. Escape embedded newlines in SOP columns.
        rows.append({k:(json.dumps(v,ensure_ascii=False) if isinstance(v,list) or k=='initial_world' else v) for k,v in g.items()})
    blob=dump(rows)
    restored=[]
    for row in csv.DictReader(io.StringIO(blob.decode())):
        row['side']=int(row['side'])
        for k in ['labels','texts','syntax','initial_world']: row[k]=json.loads(row[k])
        restored.append(row)
    assert restored==groups
    stream=''.join(json.dumps(g)+'\n' for g in restored)
    subprocess.run(['node','experiments/compare/control.mjs'],input=stream,text=True,check=True)
    out.mkdir(exist_ok=True)
    manifest=dict(seeds=seeds,sessions=len(rows),turns=12*len(rows),sha256=hashlib.sha256(blob).hexdigest(),
        circuits=fingerprint(),reader='rvss',policy_evaluated=False)
    with (out/'sessions.csv.gz').open('xb') as f:f.write(gzip.compress(blob,mtime=0))
    with (out/'manifest.json').open('x') as f:f.write(json.dumps(manifest,indent=2)+'\n')
    print(manifest)
if __name__=='__main__':build()
