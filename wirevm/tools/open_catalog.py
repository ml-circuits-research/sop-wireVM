"""Represent operations by public descriptions and observable relationships."""
from collections import Counter
from math import log
import numpy as np

from .discourse import contracts, words
from .destinations import WIDTH, terms, sketch


def phrases(service,method):
    fields = {f['name']:f for f in service['slots']}
    def collect(keys):
        return frozenset(t for k in keys for t in words(k) | words(fields[k]['description']))
    roles = method.required+method.optional
    return (frozenset(t for t in words(method.service) if not t.isdigit()),
            words(service['description']),words(method.method),method.description,
            collect(method.required),collect(method.optional),
            frozenset(w for k in roles for v in fields[k]['possible_values'] for w in words(v)))


def transitions(methods,old):
    before = set(old.required+old.optional) if old else set()
    options = []
    for c in methods:
        overlap = len(before.intersection(c.required+c.optional))
        options.append((c.transactional,len(c.required),len(c.optional),old is None,
                        old==c,old is not None and old.service==c.service,
                        old is not None and old.transactional,overlap))
    return np.arcsinh(np.array(options,np.float32))


class Catalog:
    def __init__(self,schema):
        self.methods = tuple(sorted(contracts(schema),key=lambda m:m.name))
        self.indices = {c.name:j for j,c in enumerate(self.methods)}
        if not self.methods or len(self.methods)!=len(self.indices):
            raise ValueError('expected distinct methods')
        services = {s['service_name']:s for s in schema}
        groups = [phrases(services[c.service],c) for c in self.methods]
        tags = ('service','about','method','description','required','optional','enumeration')
        representations = []
        for group in groups:
            tagged = [(key,w) for key,bag in zip(tags,group,strict=True) for w in sorted(bag)]
            representations.append(sketch([w for _,w in tagged],tagged,bound=True))
        self.desc = np.asarray(representations,np.float32)
        self.frames = np.stack([transitions(self.methods,p) for p in (None,*self.methods)])
        counts = Counter(t for g in groups for t in set().union(*g))
        self.empty = np.zeros((len(groups),len(tags)),np.float32)
        self.hits = {t:self.empty.copy() for t in counts}
        for j,g in enumerate(groups):
            for k,bag in enumerate(g):
                for t in bag:
                    self.hits[t][j,k] = log((1+len(groups))/counts[t])

    def encode(self,sop):
        literals,relations = terms(sop)
        vector = sketch(literals,relations,bound=True)
        overlap = self.empty.copy()
        for t in sorted(set(literals)&self.hits.keys()):
            overlap += self.hits[t]
        return vector,overlap
