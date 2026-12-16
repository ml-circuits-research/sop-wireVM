"""SOP Lang wires: read and write.

A wire is `@id type key=value ...`. A value is a string ("..."), a reference ($id) or an atom (anything
else). The grammar is the one of sopworld docs/language.md section 1 (sopworld/docs/language.md). A circuit
of facts holds no variables, so parse() refuses them; parse(text, variables=True) also reads the rule
patterns of a schema, where a value may be a variable (?name, kept as kind VAR). A key may repeat; the
order of the entries is kept.
"""
import json
from dataclasses import dataclass, field

STR, REF, ATOM = 'str', 'ref', 'atom'
VAR = 'var'                                        # only from parse(text, variables=True)


class SopError(ValueError):
    pass


@dataclass
class Wire:
    id: str
    type: str
    slots: list = field(default_factory=list)      # [(key, kind, value)]

    def get(self, key, default=None):
        for k, _, v in self.slots:
            if k == key:
                return v
        return default

    def all(self, key):
        return [v for k, _, v in self.slots if k == key]

    def refs(self):
        return [(k, v) for k, kind, v in self.slots if kind == REF]

    def strings(self):
        return [(k, v) for k, kind, v in self.slots if kind == STR]

    def __str__(self):
        return format_wire(self)


def _tokens(text):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c == '#':
            while i < n and text[i] != '\n':
                i += 1
            continue
        start = i
        while i < n and not text[i].isspace():
            if text[i] == '"':
                i += 1
                while i < n and text[i] != '"':
                    i += 2 if text[i] == '\\' else 1
                if i >= n:
                    raise SopError('unterminated string')
            i += 1
        yield text[start:i]


def _value(key, raw, variables=False):
    if not raw:
        raise SopError(f'the key "{key}" has an empty value')
    if raw[0] == '"':
        try:
            return STR, json.loads(raw, strict=False)
        except json.JSONDecodeError:
            raise SopError(f'a bad string under "{key}": {raw}')
    if raw[0] == '$':
        return REF, raw[1:]
    if raw[0] == '?':
        if variables and len(raw) > 1:
            return VAR, raw[1:]
        raise SopError(f'a variable in a fact: {key}={raw}')
    return ATOM, raw


def parse(text, variables=False):
    """The wires of a text, in the order written. With variables=True, ?name values (rule patterns) are read."""
    wires, current = [], None
    for tok in _tokens(text):
        if tok[0] == '@':
            current = Wire(tok[1:], None, [])
            if not current.id:
                raise SopError('a declaration without an id')
            wires.append(current)
        elif current is None:
            raise SopError(f'text before the first declaration: {tok}')
        elif current.type is None:
            if '=' in tok:
                raise SopError(f'wire @{current.id} has no type')
            current.type = tok
        else:
            key, eq, raw = tok.partition('=')
            if not eq or not key:
                raise SopError(f'expected key=value, got {tok}')
            kind, value = _value(key, raw, variables)
            current.slots.append((key, kind, value))
    for w in wires:
        if w.type is None:
            raise SopError(f'wire @{w.id} has no type')
    return wires


def format_wire(wire):
    parts = [f'@{wire.id} {wire.type}']
    for key, kind, value in wire.slots:
        if kind == STR:
            parts.append(f'{key}={json.dumps(value, ensure_ascii=False)}')
        elif kind == REF:
            parts.append(f'{key}=${value}')
        elif kind == VAR:
            parts.append(f'{key}=?{value}')
        else:
            parts.append(f'{key}={value}')
    return ' '.join(parts)


def serialize(wires):
    return '\n'.join(format_wire(w) for w in wires)
