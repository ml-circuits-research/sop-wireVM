"""Variants of the generic encoder (wirevm.model.Encoder) for a call that ties two wires. Experimental.

Like the encoder they extend, they know strings, references and numbers, and name no key and no wire type.

  pair0     a two-parameter call also binds its two wires at depth 0 (their own slots). The repository binds the
            pair at depth 3 only, where an equal word in the two wires is a small share of each point.
  slots     every slot also adds its key by itself, so that a slot with a word never seen is still seen as a slot
            (a key multiplied with an unknown word is an unknown point).
  incoming2 a wire that refers to this one is encoded with the wires that refer to it, one level further
            (the repository stops there), so that a clause shows the relation it hangs from.
  senses    a word that is a WordNet noun adds the symbols of its senses (worlds/dialogue/wordnet31-nouns.zip),
            as a number adds a code of its magnitude: two words that share a sense share part of their point.
"""
import numpy as np

from wirevm.model import Encoder
from wirevm.sop import REF

ENCODERS = {
    'repo': dict(),
    'door': dict(pair0=True, slots=True, incoming2=True),
    'door+senses': dict(pair0=True, slots=True, incoming2=True, senses=True),
}


def noun_senses():
    from wirevm.tools.ontology import NounGraph
    return NounGraph().senses


class DoorEncoder(Encoder):
    def __init__(self, dim=1024, depth=3, pair0=False, slots=False, incoming2=False, senses=False):
        super().__init__(dim, depth)
        self.pair0, self.slots, self.incoming2 = pair0, slots, incoming2
        self.senses = noun_senses() if senses else None
        self.words = {}

    def value(self, text):
        v = super().value(text)
        if self.senses is None:
            return v
        word = str(text).lower()
        got = self.words.get(word)
        if got is None:
            got = v
            ids = self.senses.get(word)
            if ids:
                got = self.unit(v + sum(self.atom('y:' + i) for i in sorted(ids)))
            self.words[word] = got
        return got

    def wire(self, wid, depth, incoming, memo):
        if not (self.slots or self.incoming2):
            return super().wire(wid, depth, incoming, memo)
        got = memo.get((wid, depth))
        if got is not None:
            return got
        w = self.wires[wid]
        v = self.atom('t:' + w.type).copy()
        for key, kind, val in w.slots:
            role = self.atom('k:' + key)
            if self.slots:
                v += self.atom('s:' + key)
            if kind == REF and val in self.wires:
                v += role * (self.wire(val, depth - 1, incoming, memo) if depth > 0 else self.atom('t:' + self.wires[val].type))
            else:
                v += role * self.value(val)
        if wid in self.position:
            v += self.atom('k:#position') * self.level('#position', self.position[wid], 0, 60)
        if depth > 0:
            for key, other in incoming.get(wid, []):
                if self.incoming2:
                    v += self.atom('i:' + key) * self.wire(other.id, depth - 1, incoming, memo)
                else:
                    v += self.atom('i:' + key) * self.wire(other.id, depth - 1, {}, {})
        v = self.unit(v)
        memo[(wid, depth)] = v
        return v

    def encode(self, vm, names):
        calls, C, S = super().encode(vm, names)
        if self.pair0:
            incoming, memo = self.index(vm), {}
            for n, (name, params) in enumerate(calls):
                ids = list(params.values())
                if len(ids) == 2:
                    a, b = (self.wire(i, 0, incoming, memo) for i in ids)
                    C[n] = self.unit(C[n] + self.atom('call:' + name) * self.atom('p:pair0') * a * b)
        return calls, np.asarray(C), S
