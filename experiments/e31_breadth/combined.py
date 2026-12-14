"""Train all six E29 variants on the union, deriving candidate strings directly from SOP slots."""
import hashlib,csv,gzip,json,os,sys,multiprocessing
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e29_facts'))
from conversation import domains,conversation,Counter
import features as f
import learn as l

original_rows=f.rows
def all_rows(name):
    if name in domains:yield from conversation(name)
    else:yield from original_rows(name)
f.rows=all_rows
f.social=['paired-recall','practice-values',*domains]
extra={}
for file in ('counts.json','additional.json'):
    extra.update(json.loads((root/file).read_text()))
f.facts.update(extra)
assert sum(d['train_items'] for d in extra.values())==143480
work=f.base/'e29/combined'
work.mkdir(exist_ok=True)
f.work=l.work=work
f.cache=l.cache=work/'cache'
l.root=root

def literal_set(name):
    h=hashlib.sha256()
    folder=f.corpus.compressed_folder(name)
    for path in sorted(folder.glob('*.csv.gz')):
        data=gzip.decompress(path.read_bytes())
        assert 1<=len(data.splitlines())<=1000
        if path.name.startswith('sources-'):h.update(data)
    with (f.corpus.folder(name)/'manifest.csv').open() as stream:
        assert next(csv.DictReader(stream))['sources_sha256']==h.hexdigest()
    values=set()
    pages=set()
    for uid,ts in f.rows(name):
        assert len(ts)==2
        pages.add(uid.split('-')[0])
        available={v for c in ts[0]['circuits'] for w in f.sop.parse(c) for _,v in w.strings()[:f.a.MAX_COPY]}
        values.update(v for c in ts[1]['circuits'] for w in f.sop.parse(c) for _,v in w.strings() if v not in available)
    assert len(pages)==extra[name]['train_items']
    return pages,values

def prepare():
    assert not f.torch.cuda.is_available()
    f.cache.mkdir(exist_ok=True)
    vocab=json.loads((f.base/'e29/vocab.json').read_text())
    assert len(vocab)==53239
    original=len(vocab)
    pages=set()
    additions=set()
    with ProcessPoolExecutor(5,mp_context=multiprocessing.get_context('fork')) as pool:
        for ids,values in pool.map(literal_set,extra):
            assert pages.isdisjoint(ids)
            pages.update(ids)
            additions.update(values)
    assert len(pages)==143480
    statistics={}
    for name in domains:
        stats=Counter()
        for uid,ts in conversation(name,stats):
            available={v for t in ts[:-1] if t['role']=='user' for c in t['circuits'] for w in f.sop.parse(c) for _,v in w.strings()[:f.a.MAX_COPY]}
            additions.update(v for c in ts[-1]['circuits'] for w in f.sop.parse(c) for _,v in w.strings() if v not in available)
        statistics[name]=dict(stats)
        print(name,stats,flush=True)
    (root/'dialogue.json').write_text(json.dumps(statistics,indent=2)+'\n')
    vocab.update(dict.fromkeys(sorted(additions-vocab.keys()),1))
    (work/'vocab.json').write_text(json.dumps(vocab))
    print(len(pages),'distinct articles',original,'to',len(vocab),'literal values',flush=True)
    with ProcessPoolExecutor(5,mp_context=multiprocessing.get_context('fork')) as pool:
        manifest=dict(pool.map(f.build,[*f.facts,*f.social]))
    counts={k:sum(v[k] for v in manifest.values()) for k in ('items','wires','targets')}
    assert sum(manifest[name]['items'] for name in f.facts)==255317
    assert all(manifest[name]['items']==statistics[name]['used'] for name in domains)
    assert counts['items']==255317+8100+7913+sum(stats['used'] for stats in statistics.values())
    (root/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(counts,flush=True)

def verify():
    assert not f.torch.cuda.is_available()
    manifest=json.loads((root/'sources.json').read_text())
    vocab=json.loads((work/'vocab.json').read_text())
    schema=f.reading.declared_schema()
    rows=l.data(manifest,vocab,schema)
    codec=f.a.Codec(schema,vocab,None,build_book=False)
    targets=items=0
    for n,(ids,b,points,last) in enumerate(l.batches(rows,1),1):
        assert not (b[3]==codec.ids[f.a.UNKNOWN]).any()
        act=b[3][:,0]
        stop=act==codec.ids[f.a.TURN]
        assert int(stop.sum())==len(ids) and ((b[2]+1<b[0].shape[1])|stop).all()
        assert len(points)==len(ids) and (last%2==1).all()
        targets+=int(((act!=codec.ids[f.a.SENT])&~stop).sum())
        items+=len(ids)
    assert items==sum(r['items'] for r in manifest.values()) and n==(items+31)//32
    assert targets==sum(r['targets'] for r in manifest.values())
    result=dict(items=items,batches=n,wires=sum(r["wires"] for r in manifest.values()),targets=targets,unknown_labels=0,literals=len(vocab),
                digest=hashlib.sha256((work/'vocab.json').read_bytes()).hexdigest())
    (root/'verified.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='verify':verify()
    elif sys.argv[1]=='train':
        meta=json.loads((root/'verified.json').read_text())
        assert meta['digest']==hashlib.sha256((work/'vocab.json').read_bytes()).hexdigest()
        l.run()
    else:raise ValueError(sys.argv[1])
