"""Compare the initial request with certified uses of each installed operation."""
from collections import Counter
from functools import lru_cache
from math import log
import numpy as np

from .destinations import terms


def tokens(sop):
    literals,edges=terms(sop)
    return (set(literals),set(edges))


class Coordinate:
    """Sparse cosine similarities against messages and against the mean direction."""
    def __init__(self, rows, group, count):
        counts=Counter(t for bag in rows for t in bag)
        self.index={t:i for i,t in enumerate(sorted(counts))}
        self.idf=np.array([log((1+len(rows))/(1+counts[t])) for t in sorted(counts)],np.float32)
        self.basis=np.stack([self.vector(bag) for bag in rows])
        self.mean=np.zeros((count,len(self.index)),np.float32)
        np.add.at(self.mean,group,self.basis)
        self.mean/=np.maximum(np.linalg.norm(self.mean,axis=1,keepdims=True),1e-8)
        self.group=group
        self.size=np.bincount(group,minlength=count)

    def vector(self,bag):
        vec=np.zeros(len(self.index),np.float32)
        ids=[self.index[t] for t in bag if t in self.index]
        if ids:
            vec[ids]=self.idf[ids]
        return vec/max(np.linalg.norm(vec),1e-8)

    def match(self,bag):
        x=self.vector(bag)
        # Use only observed terms, even for a large schema vocabulary.
        ix=np.flatnonzero(x)
        sim=self.basis[:,ix]@x[ix]
        best=np.zeros(len(self.size),np.float32)
        np.maximum.at(best,self.group,sim)
        average=np.bincount(self.group,weights=sim,minlength=len(self.size))/self.size.clip(1)
        center=self.mean[:,ix]@x[ix]
        values=np.column_stack((best,average,center))
        return np.concatenate((values,values-values.max(0)),axis=1)


class ExampleIndex:
    def __init__(self,bank,limit):
        self.keys=tuple(sorted(bank))
        self.ids={key:j for j,key in enumerate(self.keys)}
        evidence=[(i,tokens(sop)) for i,key in enumerate(self.keys) for sop in bank[key][:limit]]
        if not evidence:
            raise ValueError('expected some usage examples')
        group=np.asarray([i for i,_ in evidence])
        self.axes=[Coordinate([t[k] for _,t in evidence],group,len(self.keys)) for k in range(2)]

    @lru_cache(512)
    def scores(self,sop):
        joint=np.column_stack([axis.match(t) for axis,t in zip(self.axes,tokens(sop),strict=True)])
        return np.vstack((joint,np.zeros((1,joint.shape[1])))).astype(np.float32)

    def evidence(self,sop,methods):
        return self.scores(sop)[[self.ids.get(m,-1) for m in methods]]
