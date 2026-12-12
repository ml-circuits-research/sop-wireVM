"""The long-term memory (KB): wires found by a word, best first, never more than k.

Words that come from a sentence seldom equal the labels of an ontology, so a lookup is tolerant. It tries, in
this order, and stops at the first stage that finds something:

  1 exact       the word as written, lower case
  2 normal      the word without a plural or verb ending ("dozens" -> "dozen", "berries" -> "berry")
  3 near        labels that share most of their letter trigrams with the word (typing variants)
  4 semantic    an optional function words -> labels (an embedding index); none is built in

Two stores with this one interface, find(words, k) -> [Wire]:
  MemoryKB   dictionaries, for tests and small worlds
  SqliteKB   one file on disk. The wires stay text; an index maps a label to its wires in rank order, so a
             lookup reads at most k index rows per word, whatever the size of the store and however many
             wires a label has.
"""
import sqlite3

from .sop import parse

LABEL_KEYS = ('word', 'name', 'label', 'alias')
STAGES = ('exact', 'normal', 'near', 'semantic')


def normal(word):
    w = word.lower()
    for end, put in (('ies', 'y'), ('sses', 'ss'), ('xes', 'x'), ('ches', 'ch'), ('shes', 'sh'), ('s', ''),
                     ('ing', ''), ('ed', '')):
        if w.endswith(end) and len(w) - len(end) >= 2 and not (end == 's' and w.endswith('ss')):
            return w[:len(w) - len(end)] + put
    return w


def trigrams(word):
    w = f'  {word.lower()} '
    return {w[i:i + 3] for i in range(len(w) - 2)}


def labels_of(wire):
    return [v.lower() for k, v in wire.strings() if k in LABEL_KEYS]


class _Lookup:
    """The stages, over three small hooks that a store gives."""
    near_threshold = 0.5
    semantic = None            # optional: (words, k) -> [label]

    def labels_for(self, word, upto=STAGES):
        w = word.lower()
        if self._has(w):
            return [w], 'exact'
        if 'normal' in upto:
            found = self._by_normal(normal(w))
            if found:
                return found, 'normal'
        if 'near' in upto and len(w) >= 4:
            grams = trigrams(w)
            scored = []
            for cand in self._by_trigrams(grams):
                other = trigrams(cand)
                score = len(grams & other) / len(grams | other)
                if score >= self.near_threshold:
                    scored.append((-score, cand))
            if scored:
                return [c for _, c in sorted(scored)[:3]], 'near'
        if 'semantic' in upto and self.semantic:
            found = self.semantic([w], 3)
            if found:
                return found, 'semantic'
        return [], None

    def find(self, words, k=4, upto=STAGES):
        out, seen = [], set()
        for word in words:
            for label in self.labels_for(word, upto)[0]:
                for w in self._wires(label, k):
                    if w.id not in seen:
                        seen.add(w.id)
                        out.append(w)
                        if len(out) == k:
                            return out
        return out


class MemoryKB(_Lookup):
    def __init__(self, text=''):
        self.index, self.norm, self.tri, self.size = {}, {}, {}, 0
        for w in parse(text):
            self.add(w)

    def add(self, wire):
        self.size += 1
        for label in labels_of(wire):
            if label not in self.index:
                self.norm.setdefault(normal(label), []).append(label)
                for g in trigrams(label):
                    self.tri.setdefault(g, set()).add(label)
            self.index.setdefault(label, []).append(wire)

    def _has(self, label):
        return label in self.index

    def _by_normal(self, key):
        return self.norm.get(key, [])

    def _by_trigrams(self, grams):
        out = set()
        for g in grams:
            out |= self.tri.get(g, set())
        return out

    def _wires(self, label, k):
        return self.index.get(label, [])[:k]


class SqliteKB(_Lookup):
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('PRAGMA journal_mode=OFF')
        self.db.execute('PRAGMA synchronous=OFF')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS wire(n INTEGER PRIMARY KEY, sop TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS idx(label TEXT NOT NULL, rank INTEGER NOT NULL, n INTEGER NOT NULL,
                                           PRIMARY KEY(label, rank, n)) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS vocab(label TEXT PRIMARY KEY, norm TEXT NOT NULL) WITHOUT ROWID;
            CREATE INDEX IF NOT EXISTS vocab_norm ON vocab(norm);
            CREATE TABLE IF NOT EXISTS tri(gram TEXT NOT NULL, label TEXT NOT NULL, PRIMARY KEY(gram, label)) WITHOUT ROWID;
        ''')

    def add_many(self, rows, near=True):
        """rows: (n, sop text, [labels], rank). A smaller rank comes first in a lookup. near=False leaves
        the trigram table out (labels that are ids, not words)."""
        rows = list(rows)
        self.db.executemany('INSERT INTO wire VALUES(?, ?)', ((n, sop) for n, sop, _, _ in rows))
        self.db.executemany('INSERT OR IGNORE INTO idx VALUES(?, ?, ?)',
                            ((label.lower(), rank, n) for n, _, labels, rank in rows for label in labels))
        vocab = {label.lower() for _, _, labels, _ in rows for label in labels}
        self.db.executemany('INSERT OR IGNORE INTO vocab VALUES(?, ?)', ((v, normal(v)) for v in vocab))
        if near:
            self.db.executemany('INSERT OR IGNORE INTO tri VALUES(?, ?)', ((g, v) for v in vocab for g in trigrams(v)))
        self.db.commit()

    @property
    def size(self):
        return self.db.execute('SELECT COUNT(*) FROM wire').fetchone()[0]

    def _has(self, label):
        return self.db.execute('SELECT 1 FROM vocab WHERE label = ?', (label,)).fetchone() is not None

    def _by_normal(self, key):
        return [r[0] for r in self.db.execute('SELECT label FROM vocab WHERE norm = ? LIMIT 8', (key,))]

    def _by_trigrams(self, grams):
        marks = ','.join('?' * len(grams))
        rows = self.db.execute(f'SELECT label FROM tri WHERE gram IN ({marks}) GROUP BY label '
                               f'ORDER BY COUNT(*) DESC LIMIT 20', tuple(grams))
        return [r[0] for r in rows]

    def _wires(self, label, k):
        rows = self.db.execute('SELECT wire.sop FROM idx JOIN wire ON wire.n = idx.n WHERE idx.label = ? '
                               'ORDER BY idx.rank LIMIT ?', (label, k))
        return [parse(sop)[0] for (sop,) in rows]
