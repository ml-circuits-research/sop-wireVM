"""Append immutable, independently loadable CSV modules. Rows refer to a frozen training turn, never a test item."""
from collections import Counter,defaultdict
from catalog import db,zlib
from gateway import HOME,read
from shared import *
from publish import publish

SPACE_WORDS='assistant/editor-wording-v1'
INDEX=Path('dataset')/SPACE_WORDS/'index.csv'
COLUMNS='split source session turn variant text syntax calls writer reviewer proposal_sha256 review_sha256 position'.split()
INDEX_COLUMNS='module rows base_manifest manifest_sha256'.split()

def publish_snapshot():
    if not V2:raise RuntimeError('use WIREVM_EDITOR_VERSION=2')
    cx=db()
    assert cx.execute("SELECT v FROM meta WHERE k='dataset'").fetchone()==(fingerprint(),)
    prior=[]
    if INDEX.exists():
        with INDEX.open() as f:
            prior=list(csv.reader(f))[1:]
    start=sum(int(r[1]) for r in prior)
    total,last=cx.execute('SELECT count(*),max(rowid) FROM distinct_good').fetchone()
    assert total==last and total>=start
    if start==total:return
    writers={}
    for p in (HOME/'checked').glob('*.gz'):
        verdict=read(p)
        if verdict['valid']:
            writers[verdict['batch']]=verdict
    catalog={k:(w,v,n) for k,w,v,n in cx.execute('SELECT rowid,writer,judge,position FROM task')}
    entries=[]
    for lower in range(start,total,150000):
        upper=min(total,lower+150000)
        prefix=f'forms-{lower+1:07}-{upper:07}'
        items=defaultdict(list)
        for rank,src,record in cx.execute('SELECT number,source,payload FROM distinct_good WHERE rowid>? AND rowid<=? ORDER BY rowid',(lower,upper)):
            session,turn,text,syntax,calls,task=json.loads(zlib.decompress(record))
            batch,review,pos=catalog[task]
            v=writers[batch]
            assert v['raw']==review and v['judge']!=v['writer'] and v['control']
            items[src].append(('train',src,session,turn,rank,text,syntax,calls,v['writer'],v['judge'],batch,review,pos))
        for src,rows in sorted(items.items()):
            name=SPACE_WORDS+'/'+prefix+'/'+src
            stamp=publish(name,COLUMNS,rows)
            assert sum(1 for _ in records(name))==len(rows)
            entries.append([name,len(rows),fingerprint(),stamp])
        print(prefix,{src:len(rows) for src,rows in items.items()},flush=True)
    buf=io.StringIO(newline='')
    csv.writer(buf,lineterminator='\n').writerows([INDEX_COLUMNS,*prior,*entries])
    assert len(entries)+len(prior)<1000
    raw=buf.getvalue().encode()
    (DATA/SPACE_WORDS/'index.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
    INDEX.write_bytes(raw)
    print('cumulative',total,'sha256',sha256(raw).hexdigest())

if __name__=='__main__':publish_snapshot()
