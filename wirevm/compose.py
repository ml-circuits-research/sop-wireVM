"""Decode field-bound points without enumerating wires or retrieving circuits."""
import numpy as np
import torch

from . import vss
from .decode_vsa import Prefix
from .sop import ATOM, REF, STR, Wire, serialize


def materialize(entries):
    wires = []
    for i, (name, slots) in enumerate(entries):
        wires.append(Wire(f'w{i}', name, [(k, kind, f'w{i+v}' if kind == REF else v)
                                          for k, kind, v in slots]))
    return serialize(wires)


class Compose:
    def __init__(self, enc, net, values, max_wires=24, max_slots=32, refine=True):
        self.enc, self.net = enc, net
        self.refine = refine
        self.limit, self.max_slots = max_wires, max_slots
        self.values = tuple(values)
        self.known = set(self.values)
        self.extra = {}
        dtype = torch.float16 if vss.DEVICE == 'cuda' else torch.float32
        self.matrix = torch.empty((len(self.values), enc.dim), device=vss.DEVICE, dtype=dtype)
        for i in range(0, len(self.values), 1024):
            # Materializing the codebook should not keep a second 3 GiB table in
            # the encoder cache for each CPU worker. Retain pre-existing atoms.
            chunk = self.values[i:i+1024]
            memo = getattr(enc, 'atoms', {})
            new = ['literal:' + v for v in chunk if 'literal:' + v not in memo]
            block = np.stack([enc.value_code(STR, v) for v in chunk])
            for label in new:
                memo.pop(label, None)
            self.matrix[i:i+len(block)].copy_(torch.from_numpy(block))
        self.types = {t: enc.atom('type:' + t) for t in enc.contract.slots}
        self.arity = np.stack([enc.atom('arity:' + str(i)) for i in range(max_slots+1)])
        self.length = np.stack([enc.atom('length:' + str(i)) for i in range(1, max_wires+1)])

    def context(self, literals):
        """Only strings available in this session may extend the base inventory."""
        self.extra = {v: self.enc.value_code(STR, v) for v in literals if v not in self.known}

    def strings(self, queries, count=1):
        """Score all literal atoms for a batch of already unbound queries."""
        vectors = np.asarray(queries, dtype=np.float32)
        result = [[] for _ in queries]
        if len(self.matrix):
            x = torch.as_tensor(vectors, device=self.matrix.device, dtype=self.matrix.dtype)
            scores, indices = (x @ self.matrix.T).topk(min(count, len(self.values)))
            for row, scores_i, ids in zip(result, scores.tolist(), indices.tolist()):
                row.extend((s, STR, self.values[j]) for s, j in zip(scores_i, ids))
        for row, q in zip(result, vectors):
            row.extend((float(q @ code), STR, text) for text, code in self.extra.items())
            row.sort(reverse=True)
        return result

    def structure(self, point, state):
        """Infer type, arity and ordered keys from a point. There is no target shape argument."""
        pos = len(state.types)
        allowed = state.pending.get(pos, self.types)
        types = sorted(((float(point @ v), name) for name, v in self.types.items() if name in allowed),
                       reverse=True)
        if not types or pos >= state.limit:
            return None
        name = types[0][1]
        specs = self.enc.contract.slots[name]
        required = self.enc.contract.required[name].copy()
        upper = self.max_slots if any(s['many'] for s in specs.values()) else min(len(specs), self.max_slots)
        if upper < len(required):
            return None
        n = len(required) + int((self.arity[len(required):upper+1] @ point).argmax())
        keys = []
        for i in range(n):
            permitted = required if len(required) == n-i else specs.keys()
            allowed_keys = [k for k in sorted(permitted) if specs[k]['many'] or k not in keys]
            if not allowed_keys:
                return None
            q = point * self.enc.atom('slot:' + str(i))
            key = max(allowed_keys, key=lambda k: float(q @ self.enc.role(name, k)))
            keys.append(key)
            required.discard(key)
        return name, keys

    def wire(self, point, state, alternative=0):
        shape = self.structure(point, state)
        if not shape:
            return None
        name, keys = shape
        pos = len(state.types)
        specs = self.enc.contract.slots[name]
        queries = [point * self.enc.tag(name, i, key) for i, key in enumerate(keys)]
        lexical = [i for i, k in enumerate(keys) if 'string' in specs[k]['kinds']]
        options = {}
        if lexical:
            options = dict(zip(lexical, self.strings([queries[i] for i in lexical], alternative+1)))
        slots = []
        for i, key in enumerate(keys):
            spec, q = specs[key], queries[i]
            choices = options.get(i, [])
            for atom in spec['options']:
                choices.append((float(q @ self.enc.value_code(ATOM, atom)), ATOM, atom))
            if 'ref' in spec['kinds']:
                for dest in range(state.limit):
                    delta = dest - pos
                    if not delta:
                        continue
                    if dest < pos and state.types[dest] not in spec['targets']:
                        continue
                    if dest in state.pending and not state.pending[dest].intersection(spec['targets']):
                        continue
                    choices.append((float(q @ self.enc.value_code(REF, delta)), REF, delta))
            choices.sort(reverse=True)
            for _, kind, value in choices:
                proposed = slots + [(key, kind, value)]
                if kind == REF and self.enc.contract.advance(name, proposed, state.types, state.pending) is None:
                    continue
                if alternative and len(choices) > alternative:
                    alternative -= 1
                    continue
                slots = proposed
                break
            else:
                return None
        if alternative:
            return None
        slots = tuple(slots)
        candidate = state.candidate(name, slots)
        return ((name, slots), candidate) if candidate is not None else None

    def assemble(self, points):
        state = Prefix(self.enc, len(points))
        entries = []
        for p in points:
            result = self.wire(p, state)
            if result is None:
                return None
            entry, candidate = result
            entries.append(entry)
            state.append(*entry, candidate)
        return entries if not state.pending else None

    def circuit(self, point):
        length = 1 + int((self.length @ point).argmax())
        header = self.length[length-1]
        positions = [self.enc.atom('pos:' + str(i)) for i in range(length)]
        residual = point - (point @ header / self.enc.dim) * header
        entries = self.assemble([residual * pos for pos in positions])
        if not self.refine or not entries:
            return entries
        # Recreate the first proposal, remove the estimated contributions of all other
        # wires, and retry. Only accept a change that improves whole-circuit cosine.
        wires = self.enc.wire_points(materialize(entries))
        estimate = header + sum(pos * v for pos, v in zip(positions, wires))
        norm = np.linalg.norm(point)
        if not norm:
            return None
        scaled = point * (np.linalg.norm(estimate) / norm)
        error = scaled - estimate
        if np.linalg.norm(error) < .001 * np.linalg.norm(estimate):
            return entries
        trial = self.assemble([v + pos * error for pos, v in zip(positions, wires)])
        if trial and trial != entries:
            new_point = self.enc.sentence(materialize(trial))[0]
            if point @ new_point > point @ self.enc.unit(estimate):
                return trial
        return entries

    def stopped(self, point, state):
        if not state.types or state.pending:
            return False
        stop = point @ self.enc.atom('end:sentence')
        return bool(stop > max(point @ code for code in self.types.values()))

    @torch.no_grad()
    def propose(self, prefix, branches=1):
        seq = torch.as_tensor(np.asarray(prefix[-vss.LIMIT:]), device=vss.DEVICE, dtype=torch.float32)
        point = self.net(seq[None])[0, -1].cpu().numpy()
        if self.enc.mode == 'circuitVSS':
            entries = self.circuit(point)
            return [materialize(entries) if entries else None]
        return [self.generate(seq, point, b) for b in range(branches)]

    @torch.no_grad()
    def generate(self, seq, point, branch):
        state = Prefix(self.enc, self.limit)
        entries = []
        for i in range(self.limit+1):
            if self.stopped(point, state):
                return materialize(entries)
            result = self.wire(point, state, branch if i == 0 else 0)
            if not result:
                return None
            entry, candidate = result
            state.append(*entry, candidate)
            entries.append(entry)
            value = torch.as_tensor(candidate[0], device=seq.device, dtype=seq.dtype)
            seq = torch.cat([seq[-(vss.LIMIT-1):], value[None]])
            point = self.net(seq[None])[0, -1].cpu().numpy()
        return None
