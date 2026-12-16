"""Archive all positive semantic verdicts, before reading, deduplication or execution."""
from collections import defaultdict
from catalog import db,zlib
from export_data import HOME,INDEX,SPACE_WORDS,publish,read
from shared import *
from groups import render,group

COLS='source session turn source_template alternative_template text calls eligibility writer reviewer proposal_sha256 review_sha256 position'.split()
HEADER_='module rows base_manifest manifest_sha256'.split()

def append_modules(kind,columns,modules):
    path=INDEX.parent/(kind+'-index.csv')
    prior=list(csv.reader(path.open()))[1:] if path.exists() else []
    start=sum(int(r[1]) for r in prior)
    count=sum(len(rows) for rows in modules.values())
    if not count:
        print(kind,start,'already recorded')
        return
    folder=SPACE_WORDS+'/'+kind+f'/{start+1:07}-{start+count:07}'
    entries=[]
    for src,rows in sorted(modules.items()):
        key=folder+'/'+src
        stamp=publish(key,columns,rows)
        assert sum(1 for _ in records(key))==len(rows)
        entries.append([key,len(rows),fingerprint(),stamp])
    buf=io.StringIO(newline='')
    csv.writer(buf,lineterminator='\n').writerows([HEADER_,*prior,*entries])
    raw=buf.getvalue().encode()
    assert raw.count(b'\n')<=1000
    (DATA/SPACE_WORDS/(kind+'-index.csv.gz')).write_bytes(gzip.compress(raw,mtime=0))
    path.write_bytes(raw)
    print(kind,'added',count,'total',start+count,'sha256',sha256(raw).hexdigest())

def existing(kind):
    path=INDEX.parent/(kind+'-index.csv')
    if path.exists():
        for module in csv.DictReader(path.open()):
            assert module['base_manifest']==fingerprint()
            yield from records(module['module'])

def accepted():
    cx=db()
    done={r['proposal_sha256'] for r in existing('semantic')}
    banned={r[0] for r in cx.execute('select text from blocked')}
    block=defaultdict(list)
    stats=Counter()
    files=sorted((HOME/'checked').glob('*.gz'))
    for file in files:
        verdict=read(file)
        if verdict['batch'] in done:continue
        batch=read(HOME/'candidates'/file.name)
        assert verdict['valid'] and verdict['control'] and verdict['writer']!=verdict['judge']
        assert batch['raw']==verdict['batch'] and batch['engine']==verdict['writer']
        for row in batch['rows']:
            if not row['text']:continue
            data,t,bindings=cx.execute("""select b.data,e.turn,e.bindings from example e join episode b on b.n=e.ep
                where e.g=? order by e.idx limit 1""",(row['id'],)).fetchone()
            base=json.loads(zlib.decompress(data))[t]
            assert base['split']=='train' and group(base)[0]==row['id']
            assert render(row['original'],json.loads(bindings)).lower().strip()==base['text'].lower().strip()
            for j,phrase in enumerate(row['text'],1):
                if j in verdict['verdicts'][row['id']]:continue
                text=render(phrase,json.loads(bindings))
                use='exclude-held-out-overlap' if normalized(text) in banned or reserved(text) else 'train'
                stats[use]+=1
                block[base['source']].append([base['source'],base['session'],t,row['original'],phrase,text,base['calls'],
                       use,batch['engine'],verdict['judge'],batch['raw'],verdict['raw'],j])
    print(stats)
    append_modules('semantic',COLS,block)

if __name__=='__main__':accepted()
