"""Compare complete cached batches with fresh wireVSS encoding, including repeated labels and copies."""
import json,random
import torch
from wirevm import assistant,reading,corpus,point_cache
from wirevm.stream import convert,batches
from points import folder,base,root,write
name='scale-soda-0080'
schema=reading.declared_schema()
vocab=json.loads((base.parent/'models/e16/current/vocab.json').read_text())
path,stats=point_cache.load(folder,name,schema,vocab)
codec=assistant.Codec(schema,vocab,None,build_book=False)
with path.open('rb') as f:
    stored=next(point_cache.unpack(f))
original=[]
for _,split,ts in corpus.load(name):
    if split=='train' and all(all(t['circuits']) for t in ts):
        original.extend(codec.chunks(convert(ts)))
        if len(original)>=192:break
assert len(original)==len(stored)
for batch in (20,48):
    x=list(batches(stored,random.Random(9),batch))
    y=list(batches(original,random.Random(9),batch))
    assert all(torch.equal(t,u) for a,b in zip(x,y,strict=True) for t,u in zip(a,b,strict=True))
write(root/'cache-parity.json',dict(name=name,windows=len(original),equal_batches_at=[20,48],verified_sha256=point_cache.checksum(path)))
