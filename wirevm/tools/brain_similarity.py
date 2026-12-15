"""Read-only brainVSS similarity for E71. No policy, tool registry or text generator."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np


def unit(x):
    x = np.ascontiguousarray(x).view(np.float32)
    norm = np.linalg.norm(x)
    if not np.isfinite(norm) or not norm:
        raise ValueError('no finite direction')
    return x / norm


def lexical(words, other):
    a, b = Counter(w.casefold() for w in words), Counter(w.casefold() for w in other)
    dot = sum(n*b[k] for k,n in a.items())
    return dot / (sum(n*n for n in a.values())*sum(n*n for n in b.values()))**0.5 if dot else 0.


def cutoff(scores, truth):
    """Maximize pooled TPR + TNR with integer arithmetic. Prefer stricter ties."""
    scores = np.asarray(scores)
    truth = np.asarray(truth,dtype=bool)
    if scores.ndim!=2 or len(scores)!=len(truth) or not truth.any() or truth.all():
        raise ValueError('expected one row per labelled pair and both classes')
    pos, neg = (np.sort(scores[subset].ravel()) for subset in (truth,~truth))
    grid = np.arange(1000,0,-1)/1000
    tp = len(pos) - np.searchsorted(pos,grid)
    tn = np.searchsorted(neg,grid)
    best = np.argmax(tp*len(neg)+tn*len(pos))
    return float(grid[best])


def choose(request, candidates, score, threshold):
    """Candidates newest first. The selected field goes back to the existing memory tool."""
    if not request:
        return None, None, None
    owner, field = request
    scored = [(score(field,claim['field'],text),claim['field']) for claim,text in candidates
              if claim and claim['owner']==owner and claim['positive']]
    if not scored:
        return None, None, None
    s, nearest = max(scored,key=lambda x:x[0])
    return (owner,nearest) if s>=threshold else None, nearest, s


class Tracks:
    """Compile using the original E7 implementation, plus alternative token channels."""
    def __init__(self, nlu, words, matrix):
        base = Path(nlu).resolve()/'strategies'/'brainvss'
        sys.path[:0] = [str(base/'e7'),str(base/'e1'),str(base.parent/'rvss'/'model')]
        from sstar import Space, compile_tree
        from stars import phase
        self.compile = compile_tree
        self.word, self.shape, self.dist = Space(),Space(),Space()
        self.word.Z = lru_cache(None)(self.word.Z)
        self.shape.Z = lru_cache(None)(self.shape.Zs)
        self.dist.Z = self.word.Z
        self.lex = {w:i for i,w in enumerate(words)}
        assert matrix.shape == (len(words),128)
        generator = np.random.default_rng(71005)
        draw = lambda: generator.standard_normal((128,self.word.D))
        projection = (draw()+1j*draw()).astype(np.complex64)

        @lru_cache(None)
        def star(w):
            i = self.lex.get(w)
            if i is None or not matrix[i].any():
                return self.word.f(w)
            return phase(matrix[i].astype(np.float32) @ projection)
        self.dist.f = star

    def bag(self,words):
        return unit(sum(self.word.f(w.lower()) for w in words))

    def content(self,tree):
        return unit(self.compile(self.word,tree)[0])

    def kinds(self,tree,kap):
        assert kap.shape == (tree['n']+1,self.word.D)
        self.shape.f = kap.__getitem__
        return unit(self.compile(self.shape,dict(tree,words=range(tree['n'])))[0])

    def neighborhood(self,tree):
        return unit(self.compile(self.dist,tree)[0])


def combine(content, extra):
    return np.concatenate((content, extra))*np.float32(2**-0.5)
