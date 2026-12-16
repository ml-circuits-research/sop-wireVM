"""Active reconstruction of a finite deterministic map, with no goal labels.

An input is a tuple of moves from a reproducible origin. The reply is a
hashable public observation, or None if a move is demonstrably impossible.
A missing observation MUST raise Unobserved, never be encoded as None.
An optional external checker may return a distinguishing trace. No call
gives the learner a physical location, a desired path or a reward.
"""
from collections import deque
from dataclasses import dataclass
from .navigation import Navigation, MapLimit


class Unobserved(LookupError):
    """An experiment needs evidence the log or simulator cannot supply."""


@dataclass
class Chart:
    marks: tuple
    edges: tuple

    def locate(self, word):
        state = 0
        for a in word:
            if a not in self.edges[state]:
                return None
            state = self.edges[state][a]
        return state

    def observe(self, word):
        state = self.locate(word)
        return None if state is None else self.marks[state]


def distinguish(left, right):
    """Shortest separating word from two FULL finite charts, or None.

    This routine has access to both maps. It belongs to the external
    verifier, never inside a probe or the decision policy.
    """
    queue = deque([(0, 0, ())])
    seen = {(0, 0)}
    while queue:
        x, y, word = queue.popleft()
        if left.marks[x] != right.marks[y]:
            return word
        l, r = left.edges[x], right.edges[y]
        for a in sorted(l.keys() | r.keys(), key=repr):
            if a not in l or a not in r or left.marks[l[a]] != right.marks[r[a]]:
                return word+(a,)
            if (l[a], r[a]) not in seen:
                seen.add((l[a],r[a]))
                queue.append((l[a], r[a], word+(a,)))
    return None


class Explorer:
    """Distinguish positions by continuations, following Angluin and Rivest-Schapire.

    This is black-box inference with resets, not inference from positive-only
    logs. A finite evidence set can reject a candidate but cannot certify it.
    """
    def __init__(self, alphabet, probe, *, limit):
        self.alphabet = tuple(dict.fromkeys(alphabet))
        self.probe = probe
        self.limit = limit
        self.tests = [()]
        self.samples = {}
        self.counterexamples = []

    def ask(self, word):
        if word not in self.samples:
            if len(self.samples) >= self.limit:
                raise MapLimit(self.limit)
            value = self.probe(word)
            self.samples[word] = value
        return self.samples[word]

    def signature(self, word):
        return tuple(self.ask(word+t) for t in self.tests)

    def conjecture(self):
        # Close a table of representatives under one additional action.
        if self.ask(()) is None:
            raise ValueError('missing origin')
        self.access = [()]
        indexes = {self.signature(()):0}
        edges = []
        for prefix in self.access:
            row = {}
            for a in self.alphabet:
                word = prefix+(a,)
                if self.ask(word) is None:
                    continue
                signature = self.signature(word)
                if signature not in indexes:
                    indexes[signature] = len(self.access)
                    self.access.append(word)
                row[a] = indexes[signature]
            edges.append(row)
        return Chart(tuple(self.ask(w) for w in self.access), tuple(edges))

    def refine(self, chart, word):
        # Shorten to the first different output. Then all strict prefixes
        # in both executions exist. Replacing a prefix by the current state's
        # representative changes the final output at some adjacent cut.
        word = tuple(word)
        state = 0
        path = [state]
        for i, a in enumerate(word):
            if a not in self.alphabet:
                raise ValueError('move outside alphabet')
            nxt = chart.edges[state].get(a)
            observed = self.ask(word[:i+1])
            if observed != (None if nxt is None else chart.marks[nxt]):
                word = word[:i+1]
                break
            if nxt is None:
                raise ValueError('invalid counterexample past a blocked move')
            state = nxt
            path.append(state)
        else:
            raise ValueError('no discrepancy on the supplied trajectory')
        # At cut 0 the result is observed. At cut len(word)-1, it is
        # the prediction by construction of that final representative.
        lo, hi = 0, len(word)-1
        while hi-lo > 1:
            mid = (lo+hi)//2
            if self.ask(self.access[path[mid]]+word[mid:]) == observed:
                lo = mid
            else:
                hi = mid
        suffix = word[hi:]
        if hi == 0 or suffix in self.tests:
            raise ValueError('unstable observations or inconsistent feedback')
        self.tests.append(suffix)
        self.counterexamples.append(word)

    def learn(self, challenge):
        """challenge must disclose its coverage separately. None means no witness found."""
        while True:
            candidate = self.conjecture()
            word = challenge(candidate)
            if word is None:
                return candidate
            self.refine(candidate, word)


def plan(charts, regions, *, limit):
    """Choose destinations after learning. The actual chart index stays hidden.

    Each region is a set of acceptable observation labels. The same action
    in two worlds can return different signals. No region is fed to Explorer.
    """
    moves, marks, starts = {}, {}, []
    for i, chart in enumerate(charts):
        starts.append((i,0))
        for x, (mark, row) in enumerate(zip(chart.marks,chart.edges,strict=True)):
            marks[i,x] = mark
            moves[i,x] = {a:[(i,y)] for a,y in row.items()}
    goals = [{s for s,v in marks.items() if v in region} for region in regions]
    return Navigation(moves, marks, starts, goals, limit=limit)
