"""Shared tool policy. Inputs are public state features and the alternatives at one decision.
Only offline fitting needs SciPy. No domain names, scenes, task ids, oracle or reader model here.
"""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import blake2b
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
import io
import numpy as np

from .destinations import code,unit,WIDTH


@dataclass(frozen=True)
class Alternative:
    action:str
    arguments:tuple
    prior:float


@dataclass(frozen=True)
class Decision:
    context:tuple
    syntax:tuple
    options:tuple


@lru_cache(131072)
def token(value):
    return int.from_bytes(blake2b(value.encode(),digest_size=8,person=b'choice731').digest(),'little')


@lru_cache(65536)
def point(syntax):
    return unit([code('slot',k)*code('value',v) for k,v in syntax])


@lru_cache(65536)
def bound(syntax,action):
    return point(syntax)*code('action',action)


def vectors(row):
    # Skip raw names and identifiers. A shared action vector binds the same circuit in every domain.
    shared={}
    for a in row.options:
        if a.action not in shared:
            prefix=a.action+'/'
            shared[a.action]=tuple(token(prefix+x) for x in row.context)
        yield (shared[a.action]+tuple(token(a.action+'#'+x) for x in a.arguments),
               (row.syntax,a.action),a.prior)


class Model:
    def __init__(self,weights=None,dense=None):
        self.weights=weights or {}
        self.dense=dense

    def scores(self,row):
        if self.dense is None:
            return [a.prior for a in row.options]
        return [prior+sum(self.weights.get(k,0.) for k in keys)+float(self.dense@bound(*pair))
                for keys,pair,prior in vectors(row)]

    def save(self,path,extras=None):
        # Stable packed distribution, no pickle, no sample or vocabulary table.
        ids=sorted(self.weights)
        data=dict(keys=np.array(ids,'<u8'),values=np.array([self.weights[k] for k in ids],'<f4'),
                  vsa=np.array(self.dense,'<f4'))
        with ZipFile(path,'w') as z:
            for k,v in data.items():
                stream=io.BytesIO()
                np.save(stream,v,allow_pickle=False)
                z.writestr(ZipInfo(k+'.npy'),stream.getvalue(),compress_type=ZIP_DEFLATED)
            for name,raw in (extras or {}).items():
                z.writestr(ZipInfo(name),raw,compress_type=ZIP_DEFLATED)

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as pack:
            return cls(dict(zip(pack['keys'].tolist(),pack['values'].tolist(),strict=True)),pack['vsa'])


def fit(samples):
    """Minimize listwise cross entropy with uniform mass over all proven alternatives."""
    from scipy.sparse import csr_matrix
    from scipy.optimize import minimize
    from array import array
    lookup={}
    bindings={}
    ids=array('i')
    ind=[0]
    groups=[]
    target=[]
    offset=[]
    dense=[]
    for row,positive in samples:
        assert positive
        groups.append(len(target))
        for i,(keys,pair,base) in enumerate(vectors(row)):
            ids.extend(lookup.setdefault(key,len(lookup)) for key in keys)
            ind.append(len(ids))
            dense.append(bindings.setdefault(pair,len(bindings)))
            target.append((i in positive)/len(positive))
            offset.append(base)
    counts=np.diff([*groups,len(target)])
    sparse=csr_matrix((np.ones(len(ids)),np.asarray(ids),np.asarray(ind)),shape=(len(target),len(lookup)))
    labels=np.array(target)
    vec=np.stack([bound(*key) for key in bindings]).astype(np.float64)
    gather=np.array(dense)
    offset=np.array(offset)
    def loss(x):
        logits=sparse@x[:-WIDTH]+(vec@x[-WIDTH:])[gather]+offset
        shifted=logits-np.repeat(np.maximum.reduceat(logits,groups),counts)
        exp=np.exp(shifted)
        sums=np.add.reduceat(exp,groups)
        value=np.log(sums).sum()-labels@shifted+.5*(x@x)
        d=exp/np.repeat(sums,counts)-labels
        g=np.concatenate((sparse.T@d,vec.T@np.bincount(gather,weights=d)))+x
        return value,g
    result=minimize(loss,np.zeros(len(lookup)+WIDTH),method='L-BFGS-B',jac=True,options=dict(maxiter=45))
    assert np.isfinite(result.fun) and (result.success or result.nit==45)
    print(len(groups),'observations',len(target),'options',len(lookup),'features',
          result.nit,'iterations',result.message,'loss per decision',round(result.fun/len(groups),5),flush=True)
    return Model(dict(zip(lookup,result.x[:-WIDTH].astype(np.float32).tolist(),strict=True)),
                 result.x[-WIDTH:].astype(np.float32))
