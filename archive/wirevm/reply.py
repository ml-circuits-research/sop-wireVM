"""One field-bound point for the entire speaker turn, including sentence boundaries."""
import numpy as np

from .fields import Fields
from .compose import Compose, materialize


class ReplyFields(Fields):
    def __init__(self, dim, schema):
        super().__init__('circuitVSS', dim, schema)

    def header(self, ends):
        h = self.atom('turn-wires:' + str(ends[-1])) + self.atom('turn-parts:' + str(len(ends)))
        for i, end in enumerate(ends[:-1]):
            h += self.atom('boundary:' + str(i)) * self.atom('after:' + str(end))
        return h

    def flatten(self, circuits):
        # Local reference namespaces. Global wire positions, with no extra level of bundling.
        wires, ends = [], []
        for sop in circuits:
            if not sop:
                raise ValueError('missing reading')
            wires.extend(self.wire_points(sop))
            ends.append(len(wires))
        if not ends:
            raise ValueError('empty turn')
        return wires, ends

    def reply(self, circuits):
        wires, ends = self.flatten(circuits)
        total = self.header(ends)
        for i, wire in enumerate(wires):
            total += self.atom('pos:' + str(i)) * wire
        return self.unit(total)


class ReplyDecoder(Compose):
    """Unbind the header, then decode local references within the inferred spans."""
    def __init__(self, enc, values, max_total=128, max_parts=24, **kw):
        super().__init__(enc, None, values, max_wires=48, **kw)
        def table(role, count):
            return np.stack([enc.atom(role + str(i+1)) for i in range(count)])
        self.total = table('turn-wires:', max_total)
        self.parts = table('turn-parts:', max_parts)
        self.after = table('after:', max_total)

    def boundaries(self, point):
        n = 1 + int((self.total @ point).argmax())
        count = 1 + int((self.parts[:n] @ point).argmax())
        ends = []
        start = 0
        for i in range(count - 1):
            q = point * self.enc.atom('boundary:' + str(i))
            stop = n - (count - 1 - i)
            start += 1 + int((self.after[start:stop] @ q).argmax())
            ends.append(start)
        return ends + [n]

    def reply(self, point):
        ends = self.boundaries(point)
        spans = list(zip([0] + ends[:-1], ends))
        if any(b-a > self.limit for a,b in spans):
            return None
        header = self.enc.header(ends)
        positions = np.stack([self.enc.atom('pos:' + str(i)) for i in range(ends[-1])])

        def assemble(wires):
            out = []
            for a, b in spans:
                row = self.assemble(wires[a:b])
                if not row:
                    return None
                out.append(row)
            return out

        residual = point - (point @ header / (header @ header)) * header
        entries = assemble(positions * residual)
        if not entries or not self.refine:
            return entries
        wires, _ = self.enc.flatten(map(materialize, entries))
        estimate = header + (positions * wires).sum(0)
        norm = np.linalg.norm(point)
        if not norm:
            return None
        error = point * (np.linalg.norm(estimate) / norm) - estimate
        if np.linalg.norm(error) < .001 * np.linalg.norm(estimate):
            return entries
        trial = assemble(wires + positions * error)
        if trial and trial != entries:
            candidate = self.enc.reply(map(materialize, trial))
            if point @ candidate > point @ self.enc.unit(estimate):
                return trial
        return entries
