"""A compositional MAP code. Every structural or value decision has its own unbinding query."""
import json

import numpy as np

from .sop import REF, STR
from .vss import Positions


class Fields(Positions):
    def __init__(self, mode, dim, schema):
        if not schema or mode not in ('wireVSS', 'circuitVSS'):
            raise ValueError('field codes need a schema and a wire or circuit model')
        super().__init__(mode, dim, schema)
        for name, keys in self.contract.slots.items():
            for key, spec in keys.items():
                domain = json.dumps([sorted(spec[f]) for f in ('kinds', 'options', 'targets')])
                # Each factor is bipolar. Multiplying by the same role twice is the identity.
                self.keys[name, key] = (self.atom('type:' + name) * self.atom('key:' + key)
                                        * self.atom('domain:' + domain))

    def unit(self, v):
        return np.asarray(super().unit(v), dtype=np.float32)

    def tag(self, name, index, key):
        return self.atom('slot:' + str(index)) * self.role(name, key)

    def value_code(self, kind, value):
        if kind == REF:
            return self.atom('offset:' + str(value))
        return self.atom(('literal:' if kind == STR else 'enum:') + value)

    def local(self, name, slots):
        self.contract.check_slots(name, slots)
        point = self.atom('type:' + name) + self.atom('arity:' + str(len(slots)))
        for i, (key, kind, value) in enumerate(slots):
            tag = self.tag(name, i, key)
            point += tag + tag * self.value_code(kind, value)
        return self.unit(point)

    def linked(self, name, slots, base, pos, vectors, incoming):
        edges = list(incoming)
        for key, kind, delta in slots:
            if kind == REF and pos + delta < len(vectors):
                edges.append(self.role(name, key) * vectors[pos + delta])
        return self.unit(base + .35 * self.unit(sum(edges))) if edges else base

    def bundle_circuit(self, vectors):
        # Encode the wire count explicitly, so decoding needs no expected length.
        point = self.atom('length:' + str(len(vectors))).copy()
        for i, vector in enumerate(vectors):
            point += self.atom('pos:' + str(i)) * vector
        return self.unit(point)
