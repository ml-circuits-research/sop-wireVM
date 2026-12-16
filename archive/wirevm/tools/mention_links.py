"""Compare syntax mentions with each potential destination in a local schema."""
from collections import Counter, defaultdict
from functools import lru_cache
from math import sqrt

import numpy as np

from ..sop import REF, STR, parse
from .dialogue_space import pieces
from .effects import boolean_echo, new_coordinates


@lru_cache(maxsize=32768)
def mentions(sop):
    """Each literal stays attached to its own wire and its incoming role(s)."""
    wires = parse(sop) if sop else []
    incoming = defaultdict(list)
    for parent in wires:
        for edge, kind, target in parent.slots:
            if kind == REF:
                incoming[target].append((parent.type, edge))
    return tuple(sorted({(word, (w.type, slot), tuple(sorted(incoming[w.id])))
                         for w in wires for slot, kind, value in w.slots if kind == STR
                         for word in pieces(value)}))


def keys(mention):
    return mention[:1], mention[:2], mention


PUBLIC = 6
WIDTH = PUBLIC + 3*5


class Links:
    """No query or reply text survives in a field profile."""
    def __init__(self, fields, anchors):
        self.axes = tuple(fields)
        self.anchors = anchors
        self.names = [set(pieces(k.replace('_', ' '))) for k in fields]
        self.desc = [set(pieces(d)) for d in fields.values()]
        self.df = Counter(t for name, desc in zip(self.names, self.desc) for t in name | desc)
        self.n = 0
        self.disclosed = Counter()
        self.counts = Counter()
        self.joint = [Counter() for _ in fields]

    def observe(self, sop, obs, reply):
        if not sop:
            return
        active = (new_coordinates(obs, self.axes, reply)
                  | boolean_echo(obs, self.axes, reply, self.anchors))
        tokens = {token for m in mentions(sop) for token in keys(m)}
        self.n += 1
        self.counts.update(tokens)
        self.disclosed.update(active)
        for i, k in enumerate(self.axes):
            if k in active:
                self.joint[i].update(tokens)

    def features(self, sop):
        """Public comparison and three resolutions of local association per mention."""
        ms = mentions(sop)
        out = np.zeros((len(self.axes), max(1, len(ms)), WIDTH), np.float32)
        n = max(1, self.n)
        for j, m in enumerate(ms):
            t = m[0]
            freq = self.df[t]
            ts = [(z, self.counts[z]) for z in keys(m)]
            for i, k in enumerate(self.axes):
                name = int(t in self.names[i])
                desc = int(t in self.desc[i])
                matched = max(name, desc)
                positives = self.disclosed[k]
                values = [name, desc, matched/max(1,freq), int(matched and freq==1),
                          matched*len(t), matched*freq]
                for z, count in ts:
                    both = self.joint[i][z]
                    values.extend((count, both, both/max(1,count), both/max(1,positives),
                                   (both-count*positives/n)/sqrt(max(1,count))))
                out[i,j] = values
        return np.arcsinh(out)


class LinkedMap:
    """Optional, single-message inference with the same rVSS input and source checks."""
    def __init__(self, fields, syntax, anchors):
        from .effects import LocalMap
        self.global_map = LocalMap(fields, syntax)
        self.links = Links(fields, anchors)
        self.axes = self.links.axes

    def observe(self, sop, obs, reply):
        self.global_map.observe(sop, obs['rows'], obs['visible'], reply)
        self.links.observe(sop, obs, reply)

    def project(self, sop, facts, vocabulary, model):
        from .destinations import query
        if not sop:
            return ()
        x, aux = query(sop, self.axes, facts, True)
        global_features = np.arcsinh(self.global_map.features(sop, facts, vocabulary))
        features = np.column_stack((aux, global_features))
        scores = model(x, self.global_map.descriptors, features, self.links.features(sop))
        return tuple(k for k, y in zip(self.axes, scores, strict=True) if y >= 0)


class LinkedProjection:
    """NumPy forward pass for the compact inference archive."""
    def __init__(self, weights):
        self.weights = {k: v.astype(np.float32) for k,v in weights.items() if k != 'vocabulary'}
        self.vocabulary = tuple(weights['vocabulary'].tolist())

    def __call__(self, x, d, fields, links):
        from math import erf
        from .destinations import WIDTH as CHANNEL

        def linear(a, prefix):
            return a @ self.weights[prefix+'.weight'].T + self.weights[prefix+'.bias']

        def gelu(a):
            flat = (a*(2**-.5)).ravel()
            return a*.5*(1+np.fromiter(map(erf, flat), dtype=np.float32, count=flat.size).reshape(a.shape))

        combined = linear(np.vstack([x,d]), 'base.encode.0')
        centered = combined-combined.mean(axis=-1,keepdims=True)
        normalized = centered/np.sqrt(np.mean(centered**2, axis=-1, keepdims=True)+1e-5)
        hidden = gelu(normalized*self.weights['base.encode.1.weight']+self.weights['base.encode.1.bias'])
        b = hidden[1:]
        a = np.broadcast_to(hidden[0], b.shape)
        local = gelu(linear(gelu(linear(links, 'links.0')), 'links.2')).max(axis=1)
        dots = (x*d).reshape(len(d),2,CHANNEL).sum(axis=-1)
        z = np.column_stack((a,b,a*b,np.abs(a-b),fields,local,dots))
        return linear(gelu(linear(z,'base.score.0')), 'base.score.2').ravel()
