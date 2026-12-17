"""Vectorised BIND and BUNDLE over the exact bipolar atoms supplied by JavaScript."""
import base64
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from wirevm.tools.editor_policy import D
from wirevm.tools.runtime import request


def basis_for(pairs, cache):
    # Distinct, full 32-bit seeds for the VSA. The learned term in column 2
    # is the only quantity indexed by the smaller embedding table.
    seeds,indices=np.unique(pairs[:,:2],return_inverse=True)
    missing=[int(k) for k in seeds if int(k) not in cache]
    for i in range(0,len(missing),4096):
        part=missing[i:i+4096]
        raw=base64.b64decode(request('atoms',seeds=part),validate=True)
        bits=np.frombuffer(raw,dtype=np.uint8).reshape(len(part),D//8)
        vectors=2*np.unpackbits(bits,axis=1,bitorder='little').astype(np.int8)-1
        for k,v in zip(part,vectors,strict=True):
            cache[k]=v if k else np.zeros(D,dtype=np.int8)
    return np.stack([cache[int(k)] for k in seeds]),indices.astype(np.int32).reshape(-1,2)


def bind(pairs,starts,cache=None):
    basis,indices=basis_for(pairs,{} if cache is None else cache)
    maximum=int(np.diff(np.append(starts,len(indices))).max())
    if maximum>np.iinfo(np.int16).max:
        raise ValueError('Bundle exceeds signed 16-bit storage')
    vectors=np.empty((len(starts),D),dtype=np.int8 if maximum<=127 else np.int16)
    def fill(i):
        j=min(len(starts),i+512)
        block=indices[starts[i]:starts[j] if j<len(starts) else len(indices)]
        bound=basis[block[:,0]]*basis[block[:,1]]
        vectors[i:j]=np.add.reduceat(bound,starts[i:j]-starts[i],axis=0,dtype=vectors.dtype)
    if len(starts)<=512:
        fill(0)
    else:
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(fill,range(0,len(starts),512)))
    return vectors


def build(cache):
    from shared import fingerprint
    if str(cache['digest'])!=fingerprint():raise ValueError('Stale circuit features')
    sizes=cache['sizes']
    return bind(cache['features'],np.cumsum(sizes,dtype=np.int64)-sizes)


if __name__=='__main__':
    from wire_data import prepare
    print(build(prepare()).shape)
