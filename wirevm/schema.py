"""The TWire contracts, read from SOP Lang schema files.

A parameter of a TWire is declared twice in a schema, in two wires:

    @tool.mul.a core.slot of=tool.mul key=a kind=ref required=true                    the key holds a reference
    @tool.mul.a.accepts tool.param twire="tool.mul" key="a" position=1 accepts=num      the referred wire carries a number

load() returns, for every TWire, its parameters in order: {'tool.mul': [('a', 'num'), ('b', 'num')], ...}.
The registry (twires.register) takes a TWire's parameters from here, and the machine builds the calls it offers
from them (VM.candidates). schemas/wirevm.sop is read at import; more files are added with add_file().
"""
import os

from .sop import parse

DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'schemas', 'wirevm.sop')
KINDS = ('num', 'nominal', 'fact', 'wire')
PARAMS = {}


def add_text(text):
    found = {}
    for w in parse(text):
        if w.type != 'tool.param':
            continue
        accepts = w.get('accepts')
        if accepts not in KINDS:
            raise ValueError(f'@{w.id}: accepts={accepts} is not one of {KINDS}')
        found.setdefault(w.get('twire'), []).append((int(w.get('position')), w.get('key'), accepts))
    for name, rows in found.items():
        rows.sort()
        if [p for p, _, _ in rows] != list(range(1, len(rows) + 1)):
            raise ValueError(f'{name}: parameter positions must be 1, 2, ...')
        PARAMS[name] = [(key, kind) for _, key, kind in rows]
    return sorted(found)


def add_file(path):
    with open(path, encoding='utf-8') as fh:
        return add_text(fh.read())


add_file(DEFAULT)
