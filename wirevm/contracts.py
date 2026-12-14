"""Generic slot checks for incremental prediction. Full validation stays with the reader."""
from .sop import STR, REF, ATOM


class Contract:
    def __init__(self, schema):
        self.schema = schema
        self.slots = {t: spec['slots'] for t, spec in schema['types'].items()}
        self.required = {t: {k for k, s in slots.items() if s['required']} for t, slots in self.slots.items()}

    def check_slots(self, name, slots):
        seen = set()
        for key, kind, val in slots:
            spec = self.slots[name][key]
            if not spec['many'] and key in seen:
                raise ValueError(f'duplicate {name}.{key}')
            seen.add(key)
            if spec['options']:
                if kind != ATOM or val not in spec['options']:
                    raise ValueError(f'invalid enum under {name}.{key}')
            elif ('string' if kind == STR else kind) not in spec['kinds']:
                raise ValueError(f'invalid kind under {name}.{key}')
        if not self.required[name] <= seen:
            raise ValueError(f'missing slot under {name}')

    def advance(self, name, slots, past, pending):
        """Reject incompatible past targets. Intersect obligations at each future address."""
        pos = len(past)
        if pos in pending and name not in pending[pos]:
            return None
        future = pending.copy()
        future.pop(pos, None)
        for key, kind, delta in slots:
            if kind != REF:
                continue
            dest = pos + delta
            allowed = self.slots[name][key]['targets']
            if not delta or dest < 0:
                return None
            if dest < pos:
                if past[dest] not in allowed:
                    return None
            else:
                future[dest] = set(allowed).intersection(future.get(dest, allowed))
                if not future[dest]:
                    return None
        return future
