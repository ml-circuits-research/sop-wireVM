"""TWires: the instructions of the machine, and the registry that holds them.

A TWire has a type name, typed parameters (each a reference to a wire of working memory) and a function that
carries out its meaning. The core knows no TWire by name: everything goes through TWIRES, so a new TWire is
one register() call, in this file or in a plugin module (wirevm/plugins/, load_plugin()).

The minimal set for validation (docs/specs/DS/DS02-twires.md; contracts as wires in schemas/wirevm.sop):

  tier 0  tw.add tw.sub tw.mul tw.div   make a new vm.num wire from two wires that carry numbers
          tw.halt                       end the run; the answer is the referred wire
  tier 1  tw.kb-find                    bring KB wires about the referred wire into WMem (tolerant, at most k)
  tier 2  tw.ctx-find                   bring CTXT statements about the referred wire into WMem (at most k)
"""
import importlib
from dataclasses import dataclass

from .schema import PARAMS as SCHEMA
from .sop import ATOM, REF, Wire
from .vm import Refused, fmt

P = (1 << 61) - 1          # the field of the fingerprints used by the trace search (search.py)

KINDS = {
    'wire': lambda vm, ref: True,
    'num': lambda vm, ref: vm.value(ref) is not None,
    'nominal': lambda vm, ref: vm.wmem[ref].type == 'syntax.nominal',
    'fact': lambda vm, ref: vm.is_fact(ref),
}


@dataclass
class TWire:
    name: str
    params: list              # [(key, kind)]; kind is a key of KINDS
    run: callable             # (vm, call) -> ids of the wires it made or brought
    tier: int = 0
    commutative: bool = False
    pure: callable = None     # for a TWire that only computes a number: (a, b) -> number, or None when undefined
    fp: callable = None       # the same computation in the field Z_P, for the anti-shortcut fingerprint
    solve: callable = None    # (a, target) -> the b with pure(a, b) == target, or None; lets the search look b up

    def accepts(self, vm, kind, ref):
        return KINDS[kind](vm, ref)


TWIRES = {}


def register(name, params=None, run=None, **options):
    """Add a TWire. Its parameters come from the schema (schemas/wirevm.sop, wirevm.schema): a TWire the
    schema declares is registered with the schema's parameters, and params, if given, must agree. A TWire
    the schema does not declare must give params. With pure= and no run=, the TWire derives a vm.num wire
    from its two number wires."""
    declared = SCHEMA.get(name)
    if declared is not None and params is not None and list(params) != declared:
        raise ValueError(f'{name}: the code says {list(params)}, the schema says {declared}')
    if declared is None and params is None:
        raise ValueError(f'{name}: not declared in a schema; declare it (tw.param wires) or give params')
    params = declared if declared is not None else list(params)
    if run is None:
        pure = options['pure']

        def run(vm, call):
            v = pure(vm.value(call.get('a')), vm.value(call.get('b')))
            if v is None:
                raise Refused(f'{name}: no result')
            w = Wire(vm.new_id('r'), 'vm.num', [('value', ATOM, fmt(v)), ('by', REF, call.id)])
            vm.into_wmem(w, call.id)
            return [w.id]
    TWIRES[name] = TWire(name, params, run, **options)
    return TWIRES[name]


def load_plugin(module):
    """Import a module that registers TWires, for example 'wirevm.plugins.percent'."""
    return importlib.import_module(module)


def _halt(vm, call):
    ref = call.get('answer')
    vm.answer = vm.read_answer(ref)
    vm.answer_wire = ref
    vm.halted = True
    return []


def _kb_find(vm, call):
    if vm.room() <= 0:
        raise Refused('working memory is full')
    if vm.kb is None:
        return []
    made = []
    for w in vm.kb.find(vm.words_of(call.get('about')), vm.k):
        if vm.room() > 0 and vm.into_wmem(w, call.id):
            made.append(w.id)
    return made


def _ctx_find(vm, call):
    """Statements of CTXT that share a word with the referred wire: the most recent first, at most k
    statements, each brought whole (a statement is the wires that hang together through references)."""
    if vm.room() <= 0:
        raise Refused('working memory is full')
    words = {x.lower() for x in vm.words_of(call.get('about'))}
    made, statements = [], 0
    for w in reversed(list(vm.ctxt.values())):
        if w.id in vm.wmem or not words & {v.lower() for _, v in w.strings()}:
            continue
        group = [x for x in vm.statement(w.id) if x.id not in vm.wmem]
        if len(group) > vm.room():
            break
        for x in group:
            vm.into_wmem(x, call.id)
            made.append(x.id)
        statements += 1
        if statements == vm.k:
            break
    return made


NUM2 = [('a', 'num'), ('b', 'num')]
register('tw.add', None, pure=lambda a, b: a + b, fp=lambda a, b: (a + b) % P, solve=lambda a, t: t - a, commutative=True)
register('tw.sub', None, pure=lambda a, b: a - b, fp=lambda a, b: (a - b) % P, solve=lambda a, t: a - t)
register('tw.mul', None, pure=lambda a, b: a * b, fp=lambda a, b: a * b % P, solve=lambda a, t: t / a if a else None,
         commutative=True)
register('tw.div', None, pure=lambda a, b: a / b if b else None, fp=lambda a, b: a * pow(b, P - 2, P) % P if b else None,
         solve=lambda a, t: a / t if t else None)
register('tw.halt', None, _halt)
register('tw.kb-find', None, _kb_find, tier=1)
register('tw.ctx-find', None, _ctx_find, tier=2)
