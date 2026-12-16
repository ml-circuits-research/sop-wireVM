"""Circuits and texts as sequences of tokens, and back: what a sequence model reads and writes.

A sequence model (wirevm/wirelm.py) reads the wires of the input and writes the wires of the output, one token
at a time, as a language model writes words. This module turns wires into tokens and tokens into wires. It
knows no wire type and no key: types, keys and atoms are tokens taken from the data.

  a wire           <w> T:<type> then, per slot, K:<key> and the value
  a string value   its words, one token each (numbers digit by digit), then <e>
  an atom          A:<atom>
  a reference      P:<n>, the position of the referenced wire among all wires so far (input wires first)
  a text           its words and punctuation, one token each (numbers digit by digit)

Strings are cut into words and punctuation the same way as texts, so a word read from the text and the same
word in a wire are the same token. That is what lets the realisation of a circuit be learned from readings:
every word of a reading is a literal of its circuit (99.93% of the words of 7,471 GSM8K questions, DS33).
"""
import re

from .sop import ATOM, REF, STR, Wire, format_wire

TOKEN = re.compile(r"\d|[^\W\d]+|[^\w\s]")
SPECIAL = ['<pad>', '<bos>', '<sep>', '<eos>', '<unk>', '<w>', '<e>', '<sp>', '<g>', '<text>', '<wires>', '<doc>']
MAX_POINTER = 1024


def _space(prev, tok):
    """Whether the default joining puts a space between two tokens."""
    if prev.isdigit() and tok.isdigit():
        return False
    if re.match(r'[^\w\s]', tok) and tok not in '($"\'':
        return False
    if prev in '($':
        return False
    return True


def words(text):
    """Words, single digits and punctuation, in order, with <sp> or <g> where the text spaces them otherwise
    than the default (a space between words, none before punctuation or inside a number), so that join gives
    the text back exactly (runs of white space become one space)."""
    out, prev, end = [], None, None
    for m in TOKEN.finditer(text):
        tok = m.group()
        if prev is not None:
            spaced = m.start() > end
            if spaced != _space(prev, tok):
                out.append('<sp>' if spaced else '<g>')
        out.append(tok)
        prev, end = tok, m.end()
    return out


def join(tokens):
    """The text of word tokens (the inverse of words)."""
    out, prev, force = '', None, None
    for tok in tokens:
        if tok in ('<sp>', '<g>'):
            force = tok
            continue
        if prev is None:
            out = tok
        else:
            spaced = _space(prev, tok) if force is None else force == '<sp>'
            out += (' ' if spaced else '') + tok
        prev, force = tok, None
    return out


def wires_to_tokens(wires, offset=0, index=None):
    """Tokens of these wires. offset: how many wires come before them (the input, for an output); index: their
    positions by id, filled as the wires are written."""
    index = {} if index is None else index
    for n, w in enumerate(wires):
        index[w.id] = offset + n
    out = []
    for w in wires:
        out += ['<w>', 'T:' + w.type]
        for key, kind, value in w.slots:
            out.append('K:' + key)
            if kind == STR:
                out += words(value) + ['<e>']
            elif kind == REF:
                out.append(f'P:{index[value]}' if value in index else '<unk>')
            else:
                out.append('A:' + value)
    return out


def text_to_tokens(text):
    return words(text)


def tokens_to_wires(tokens, offset=0, prefix='o'):
    """Wires from tokens written by a model. Returns (wires, problems): a malformed piece is skipped and named,
    never repaired. A pointer below offset names an input wire, in<n>; the others name output wires, o1, o2, ..."""
    wires, problems = [], []
    name = lambda p: f'in{p}' if p < offset else f'{prefix}{p - offset + 1}'
    current, i = None, 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == '<w>':
            if current is not None:
                (wires.append(current) if current.type else problems.append('a wire without a type'))
            current = Wire(name(offset + len(wires)), None, [])
        elif current is None:
            problems.append(f'a token before the first wire: {tok}')
        elif tok.startswith('T:') and current.type is None:
            current.type = tok[2:]
        elif tok.startswith('K:'):
            key = tok[2:]
            nxt = tokens[i + 1] if i + 1 < len(tokens) else '<e>'
            if nxt.startswith('A:'):
                current.slots.append((key, ATOM, nxt[2:]))
                i += 1
            elif nxt.startswith('P:'):
                current.slots.append((key, REF, name(int(nxt[2:]))))
                i += 1
            else:
                j = i + 1
                while j < len(tokens) and tokens[j] != '<e>' and (tokens[j] in ('<sp>', '<g>', '<') or not tokens[j].startswith(('K:', 'T:', 'A:', 'P:', '<'))):
                    j += 1
                if j == i + 1:
                    problems.append(f'an empty value under {key}')
                else:
                    current.slots.append((key, STR, join(tokens[i + 1:j])))
                i = j if j < len(tokens) and tokens[j] == '<e>' else j - 1
        else:
            problems.append(f'an unexpected token: {tok}')
        i += 1
    if current is not None:
        (wires.append(current) if current.type else problems.append('a wire without a type'))
    known = {w.id for w in wires} | {f'in{p}' for p in range(offset)}
    for w in wires:
        for key, value in w.refs():
            if value not in known:
                problems.append(f'{w.id}.{key} points to no wire')
    return wires, problems


def circuit(wires):
    return '\n'.join(format_wire(w) for w in wires)


class Vocabulary:
    """Token <-> integer. Built from training rows only; a token not seen there is <unk>."""

    def __init__(self, tokens=()):
        self.itos = list(SPECIAL) + [f'P:{n}' for n in range(MAX_POINTER)]
        seen = set(self.itos)
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                self.itos.append(tok)
        self.stoi = {t: n for n, t in enumerate(self.itos)}

    def __len__(self):
        return len(self.itos)

    def encode(self, tokens):
        unk = self.stoi['<unk>']
        return [self.stoi.get(t, unk) for t in tokens]

    def decode(self, ids):
        return [self.itos[n] for n in ids]
