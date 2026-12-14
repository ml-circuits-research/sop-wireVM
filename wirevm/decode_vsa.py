"""Incremental schema state and the legacy closed-set control. Field models use wirevm.compose."""
import numpy as np
import torch
from torch.nn import functional as F

from . import lexicon, vss, wireseq
from .sop import REF, Wire, parse, serialize


def dictionary(enc, name, path=None, release=None):
    """A wire is an observed type and slots. Pointers are relative to the current position."""
    entries = {}
    circuits = lexicon.unpack(path, release) if path else lexicon.training(name)
    for sop in circuits:
        if enc.mode == 'circuitVSS':
            entries[sop] = enc.sentence(sop)[0]
            continue
        ws = parse(sop)
        positions = {w.id: i for i, w in enumerate(ws)}
        for i, (w, vec) in enumerate(zip(ws, enc.sentence(sop, local_only=True), strict=True)):
            slots = tuple((k, kind, positions[v]-i if kind == REF else v) for k, kind, v in w.slots)
            entries.setdefault((w.type, slots), vec)
    if enc.mode == 'wireVSS':
        entries[None] = enc.atom('end:sentence')
    return list(entries), torch.tensor(np.asarray(list(entries.values())), dtype=torch.float32, device=vss.DEVICE)


class Prefix:
    """Committed local points, earlier reference sources and unresolved type constraints."""
    def __init__(self, enc, max_wires=24):
        self.enc = enc
        self.limit = max_wires
        self.types, self.points = [], []
        self.incoming = [[] for _ in range(max_wires)]
        self.pending = {}

    def candidate(self, name, slots):
        pos = len(self.types)
        if pos >= self.limit or any(pos + d >= self.limit for _, typ, d in slots if typ == REF):
            return None
        future = self.enc.contract.advance(name, slots, self.types, self.pending)
        if future is None:
            return None
        local = self.enc.local(name, slots)
        vector = self.enc.linked(name, slots, local, pos, self.points, self.incoming[pos])
        return vector, local, future

    def append(self, name, slots, candidate):
        pos = len(self.types)
        _, local, self.pending = candidate
        for key, typ, delta in slots:
            if typ == REF and delta > 0:
                self.incoming[pos+delta].append(self.enc.atom('inverse')*self.enc.role(name, key)*local)
        self.points.append(local)
        self.types.append(name)


def ranked(predicted, entries, vectors, state):
    """First retrieve local candidates, then re-encode them in their actual prefix before ranking."""
    indices = (vectors @ predicted).topk(min(256, len(entries))).indices.tolist()
    if state is None:
        return [(i, None) for i in indices]
    query = predicted.cpu().numpy()
    options = []
    for i in indices:
        entry = entries[i]
        if entry is None:
            if state.points and not state.pending:
                options.append((float(query @ state.enc.atom('end:sentence')), i, None))
            continue
        candidate = state.candidate(*entry)
        if candidate is not None:
            options.append((float(query @ candidate[0]), i, candidate))
    options.sort(key=lambda x: -x[0])
    return [(i, candidate) for _, i, candidate in options]


@torch.no_grad()
def generate(net, prefix, entries, vectors, max_wires=24, branch=0, enc=None):
    """Generate wires. Reject unresolved references at stop. The caller checks full reader validity."""
    seq = torch.tensor(np.asarray(prefix), dtype=torch.float32, device=vss.DEVICE)
    state = Prefix(enc, max_wires) if enc and enc.contract else None
    output = []
    last = 0
    for pos in range(max_wires+1):
        predicted = net(seq[-vss.LIMIT:][None])[0, -1]
        for index, candidate in ranked(predicted, entries, vectors, state):
            choice = entries[index]
            if choice is None:
                if output and pos > last:
                    return serialize(output)
                continue
            if pos >= max_wires:
                return None
            kind, slots = choice
            targets = [pos+v for _, typ, v in slots if typ == REF]
            if any(t < 0 or t >= max_wires for t in targets):
                continue
            if pos == 0 and branch:
                branch -= 1
                continue
            last = max([last, *targets])
            output.append(Wire(f'w{pos}', kind, [(k, typ, f'w{pos+v}' if typ == REF else v) for k, typ, v in slots]))
            if state is not None:
                state.append(kind, slots, candidate)
                point = torch.as_tensor(candidate[0], dtype=seq.dtype, device=seq.device)
            else:
                point = vectors[index]
            seq = torch.cat((seq, point[None]))
            break
        else:
            return None
    return None


class DecodeVSA:
    def __init__(self, enc, net, name, path=None, release=None):
        from .fields import Fields
        if isinstance(enc, Fields):
            raise ValueError('field models require Compose with literal atoms')
        self.enc, self.net = enc, net
        self.entries, vectors = dictionary(enc, name, path, release)
        self.vectors = F.normalize(vectors, dim=-1) * enc.dim**.5

    @torch.no_grad()
    def propose(self, prefix, branches=1):
        if self.enc.mode == 'circuitVSS':
            seq = torch.tensor(np.asarray(prefix[-vss.LIMIT:]), device=vss.DEVICE, dtype=torch.float32)
            predicted = self.net(seq[None])[0, -1]
            return [self.entries[int((self.vectors @ predicted).argmax())]]
        return [generate(self.net, prefix, self.entries, self.vectors, branch=i, enc=self.enc) for i in range(branches)]


def same(a, b):
    return bool(a and b) and wireseq.wires_to_tokens(parse(a)) == wireseq.wires_to_tokens(parse(b))
