"""Semantic-points, small check: from symbolic frames to vectors.

A semantic-point is a normalised sum of role x filler bindings (elementwise product of +-1 atoms and sense vectors).
Arms differ only in the sense vector of a content word:
  id     the word's own atom (control: no meaning between different words)
  wn     + its first WordNet sense and three levels above it (synonyms share the sense atom)
  co     + a vector counted from the words it appears with in the training sentences (random indexing)
  wnco   both
'bag' drops the roles (every term bound to the same BAG role): the control for structure.
"""
import hashlib
import numpy as np

D = 1024


def atom(label):
    seed = int.from_bytes(hashlib.blake2b(label.encode(), digest_size=8).digest(), 'little')
    return (np.random.default_rng(seed).integers(0, 2, D) * 2 - 1).astype(np.float32)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


def wordnet_vectors(vocab):
    import nltk
    import os
    if os.environ.get('SP_NLTK'):                      # folder that holds corpora/wordnet
        nltk.data.path.insert(0, os.environ['SP_NLTK'])
    from nltk.corpus import wordnet as wn
    pos = {'n': wn.NOUN, 'v': wn.VERB, 'a': wn.ADJ}
    out, found = {}, 0
    for lemma, p in vocab:
        syns = wn.synsets(lemma, pos[p]) if p in pos else []
        if not syns:
            syns = wn.synsets(lemma)
        if not syns:
            continue
        s, v, w = syns[0], None, 1.0
        v = atom('syn:' + s.name())
        for _ in range(3):
            up = s.hypernyms()
            if not up:
                break
            s, w = up[0], w * 0.6
            v = v + w * atom('syn:' + s.name())
        out[(lemma, p)] = unit(v)
        found += 1
    return out, found


def cooccurrence_vectors(sentences, vocab, min_count=5):
    """Random indexing over training sentences: a word's vector is the idf-weighted sum of the index vectors of the
    other content words of its sentences; the common direction is removed. Counting only, nothing is fitted."""
    lemmas = sorted({l for l, _ in vocab})
    row = {l: i for i, l in enumerate(lemmas)}
    df = np.zeros(len(lemmas))
    for sent in sentences:
        for l in set(sent):
            df[row[l]] += 1
    n = max(1, len(sentences))
    idf = np.log((n + 1) / (df + 1)).astype(np.float32)
    index = np.stack([atom('idx:' + l) for l in lemmas]) * idf[:, None]
    ctx = np.zeros((len(lemmas), D), dtype=np.float32)
    for sent in sentences:
        ids = [row[l] for l in set(sent)]
        if len(ids) < 2:
            continue
        total = index[ids].sum(0)
        ctx[ids] += total[None, :] - index[ids]
    keep = df >= min_count
    mean = ctx[keep].sum(0) / max(1, keep.sum())
    out = {}
    for l, i in row.items():
        if keep[i]:
            v = ctx[i] - mean * (np.linalg.norm(ctx[i]) / (np.linalg.norm(mean) + 1e-9)) * 0.9
            out[l] = unit(v)
    return out, int(keep.sum())


class Table:
    """Rows: content words, then participants and fixed atoms; and role vectors."""

    def __init__(self, vocab, atoms, roles, mode, wn=None, co=None):
        self.word = {}
        rows = []
        for key in vocab:
            v = 0.5 * atom('w:' + key[0]) / np.sqrt(D)          # the word's own identity, at half weight
            if mode in ('wn', 'wnco') and wn and key in wn:
                v = v + wn[key]
            if mode in ('co', 'wnco') and co and key[0] in co:
                v = v + co[key[0]]
            if mode == 'id':
                v = atom('w:' + key[0]) / np.sqrt(D)
            self.word[key] = len(rows)
            rows.append(unit(v))
        self.first, self.second = len(rows), len(rows) + 1
        rows += [atom('part:self') / np.sqrt(D), atom('part:other') / np.sqrt(D)]
        self.atom = {}
        for a in atoms:
            self.atom[a] = len(rows)
            rows.append(atom('a:' + a) / np.sqrt(D))
        self.W = np.stack(rows).astype(np.float32)
        self.Wswap = self.W.copy()
        self.Wswap[[self.first, self.second]] = self.W[[self.second, self.first]]
        self.role = {}
        R = []
        for r in roles:
            v = np.ones(D, dtype=np.float32)
            if r != 'BAG':
                for part in r.split('.'):
                    v = v * atom('role:' + part)
            self.role[r] = len(R)
            R.append(v)
        self.R = np.stack(R)


def index_turn(sentences, table, bag=False):
    """Integer arrays of one turn: word row, role row, weight, sentence starts."""
    w, r, wt, starts = [], [], [], []
    for terms in sentences:
        begin = len(w)
        for weight, role, kind, value in terms:
            if bag:
                if kind not in ('w', 'p') or role in ('AUX', 'FORM'):
                    continue
                role = 'BAG'
            if kind == 'w':
                w.append(table.word[value])
            elif kind == 'p':
                w.append(table.first if value == 'first' else table.second)
            else:
                w.append(table.atom[value])
            r.append(table.role[role])
            wt.append(weight)
        if len(w) > begin:
            starts.append(begin)
    return (np.asarray(w, dtype=np.int32), np.asarray(r, dtype=np.int16), np.asarray(wt, dtype=np.float32),
            np.asarray(starts, dtype=np.int32))


def turn_vector(idx, table, swapped=False):
    w, r, wt, starts = idx
    if len(w) == 0:
        return np.zeros(D, dtype=np.float32)
    W = table.Wswap if swapped else table.W
    m = W[w] * table.R[r] * wt[:, None]
    s = np.add.reduceat(m, starts, axis=0)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    return unit(s.sum(0)).astype(np.float32)
