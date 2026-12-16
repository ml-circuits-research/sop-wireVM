"""Closed, read-only copy of public service results. No access to customer goals."""
from dataclasses import dataclass
from hashlib import sha256
import json


def digest(key):
    return sha256(json.dumps(key, sort_keys=True, separators=tuple(',:')).encode()).hexdigest()


@dataclass(frozen=True)
class Receipt:
    operation: tuple
    arguments: tuple
    rows: tuple


class Table:
    def __init__(self, service, records):
        self.spec = {(service['service_name'], i['name']): i for i in service['intents']
                     if not i['is_transactional']}
        self.rows = {key: {} for key in self.spec}
        self.sources = {}
        for name, source, rows in records:
            for row in rows:
                ref = digest((name, row))
                self.rows[name][ref] = dict(row)
                self.sources.setdefault(ref, []).append(source)

    def read(self, operation, arguments):
        spec = self.spec.get(operation)
        if not spec:
            return None
        defaults = spec['optional_slots']
        required = set(spec['required_slots'])
        if not required <= arguments.keys() <= required.union(defaults):
            return None
        if any(not arguments[k] or arguments[k] == 'dontcare' for k in required):
            return None
        match = {k:v for k,v in (defaults | arguments).items() if v != 'dontcare'}
        refs = tuple(sorted(ref for ref, row in self.rows[operation].items()
                            if match.items() <= row.items()))
        return Receipt(operation, tuple(sorted(arguments.items())), refs)

    def present(self, receipt, template):
        if not receipt or not receipt.rows:
            return None, ''
        ref = receipt.rows[0]
        return ref, template.format(**self.rows[receipt.operation][ref])


def session_read(table, session, operation, arguments):
    """Partition service observations by caller before selecting even a single result."""
    if not session or '@' in session:
        raise ValueError('a single session identifier is required')
    receipt = table.read(operation, arguments)
    if receipt is None:
        return None
    rows = tuple(ref for ref in receipt.rows
                 if any(source.partition('@')[0] == session for source in table.sources[ref]))
    return Receipt(receipt.operation, receipt.arguments, rows)
