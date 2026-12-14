"""Lossless cache of wireVSS float16 input windows with target positions and copy pointers."""
import csv,json,struct
from hashlib import sha256
from pathlib import Path
import numpy as np
import pyarrow as pa
from . import assistant,corpus

header=struct.Struct('<III')
width=assistant.DIM+assistant.ATOM_DIM
def key(name,schema,vocab):
    with (corpus.folder(name)/'manifest.csv').open() as f:
        digest=next(csv.DictReader(f))['sha256']
    version=sha256(json.dumps([schema,vocab,assistant.CONTEXT,width],ensure_ascii=False).encode())
    for file in ['assistant.py','fields.py','vss.py','model.py','sop.py']:
        version.update((Path(__file__).parent/file).read_bytes())
    return dict(source=digest,version=version.hexdigest())

def pack(group):
    # Group identical rows only inside the same block, including repeated controls and window overlap.
    index={}
    layouts=[]
    for x,y in group:
        assert x.dtype==np.float16 and x.shape[1]==width
        layouts.append(([index.setdefault(row.tobytes(),len(index)) for row in x],y))
    layout=json.dumps(layouts,separators=(',',':')).encode()
    raw=layout+b''.join(index.keys())
    payload=pa.compress(raw,codec='zstd',asbytes=True)
    return header.pack(len(payload),len(raw),len(layout))+payload

def unpack(f):
    while prefix:=f.read(header.size):
        size,n,cut=header.unpack(prefix)
        raw=pa.decompress(f.read(size),decompressed_size=n,codec='zstd',asbytes=True)
        points=np.frombuffer(raw,dtype=np.float16,offset=cut).reshape(-1,width)
        yield [(points[indices],[(i,a,s) for i,a,s in labels]) for indices,labels in json.loads(raw[:cut])]

def checksum(path):
    h=sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**22),b''):h.update(block)
    return h.hexdigest()


def load(folder,name,schema,vocab):
    meta=json.loads((folder/(name+'.json')).read_text())
    identity=key(name,schema,vocab)
    target=folder/(name+'.vsa')
    if any(meta[k]!=v for k,v in identity.items()) or checksum(target)!=meta['sha256']:
        raise ValueError('Stale or damaged point cache for '+name)
    return target,meta['stats']
