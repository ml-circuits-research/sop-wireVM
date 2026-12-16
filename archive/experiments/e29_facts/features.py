"""Build both representations of exactly the same final-answer examples."""
import json,sys,hashlib,gzip,csv
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import numpy as np
import torch
from pool import root,base,work,corpus,reading,norm
from prepare_mix import encode,size,positions
from wirevm import assistant as a,point_cache,sop
from wirevm.reply import ReplyFields
sys.path.insert(0,str(root.parent/'e18_topics'))
from questions import social,practice

facts=json.loads((root/'counts.json').read_text())
if (root/'extra.json').exists():facts.update(json.loads((root/'extra.json').read_text()))
cache=work/'cache'

def rows(name):
    if name in social:
        yield from practice(name)
    else:
        for uid,split,ts in corpus.load(name):
            if split=='train':yield uid,ts

def vocabulary():
    vocab=json.loads((base/'models/e16/current/vocab.json').read_text())
    extra=set()
    for name in facts:
        folder=corpus.compressed_folder(name)
        h=hashlib.sha256()
        for f in sorted(folder.glob('sources-*.csv.gz')):h.update(gzip.decompress(f.read_bytes()))
        with (corpus.folder(name)/'manifest.csv').open() as f:assert h.hexdigest()==next(csv.DictReader(f))['sources_sha256']
        for uid,ts in rows(name):
            if uid.endswith('-0'):
                for c in ts[-1]['circuits']:
                    extra.update(v for w in sop.parse(c) for _,v in w.strings() if v not in vocab)
    vocab.update(dict.fromkeys(sorted(extra),1))
    (work/'vocab.json').write_text(json.dumps(vocab))
    if not (root/'extra.json').exists():
        (work/'simple-vocab.json').write_text(json.dumps(vocab))
    print('additional training literals',len(extra),flush=True)

def build(name):
    torch.set_num_threads(1)
    vocab=json.loads((work/'vocab.json').read_text())
    schema=reading.declared_schema()
    wire=a.Codec(schema,vocab,None,build_book=False)
    turn=ReplyFields(8192,schema)
    meta=Counter()
    pending=[]
    ids=hashlib.sha256()
    points={}
    index=[]
    offsets=[0]
    with (cache/(name+'.vsa')).open('wb') as f:
        for uid,ts in rows(name):
            assert ts[-1]['role']=='assistant' and all(t['role']==('user','assistant')[i%2] for i,t in enumerate(ts))
            while len(ts)>2 and sum(map(positions,ts[:-1]))+1>88:
                ts=ts[2:]
                meta['omitted_exchanges']+=1
            assert sum(map(positions,ts))<=160 and sum(map(positions,ts[:-1]))+1<=88
            row=encode(wire,ts)
            if row is None:
                assert name in social,(uid,ts[-1]['text'])
                meta['skipped_unrepresentable']+=1
                continue
            pending.append(row)
            if len(pending)>=128:
                f.write(point_cache.pack(pending))
                pending=[]
            ids.update((uid+'\n').encode())
            for t in ts:
                key=tuple(t['circuits'])
                if key not in points:
                    value=np.clip(np.rint(turn.reply(key)*24),-127,127).astype(np.int8)
                    points[key]=(len(points),value)
                index.append(points[key][0])
            offsets.append(len(index))
            meta.update(items=1,wires=sum(map(size,ts)),targets=size(ts[-1]))
        if pending:f.write(point_cache.pack(pending))
    if name in facts:
        for k in ('items','wires','targets'):assert facts[name]['train_'+k]==meta[k]
    np.savez(cache/(name+'.npz'),values=np.stack([v for _,v in points.values()]),index=np.asarray(index),offsets=np.asarray(offsets))
    result=dict(**meta,ids=ids.hexdigest(),**point_cache.key(name,schema,vocab),
                wire=point_cache.checksum(cache/(name+'.vsa')),turn=point_cache.checksum(cache/(name+'.npz')))
    print(name,dict(meta),flush=True)
    return name,result

if __name__=='__main__':
    assert not torch.cuda.is_available()
    cache.mkdir(exist_ok=True)
    vocabulary()
    with ProcessPoolExecutor(5) as p:
        out=dict(p.map(build,[*facts,*social]))
    (root/'sources.json').write_text(json.dumps(out,indent=2)+'\n')
