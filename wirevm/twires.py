"""TWires: the instructions of the machine, and the registry that holds them.

A TWire has a type name, typed parameters (each a reference to a wire of working memory) and a function that
carries out its meaning. The core knows no TWire by name: everything goes through TWIRES, so a new TWire is
one register() call, in this file or in a plugin module (wirevm/tools/, load_plugin()).

The minimal set for validation (docs/specs/DS/DS02-twires.md; contracts as wires in schemas/wirevm.sop):

  tier 0  tool.add tool.sub tool.mul tool.div   make a new vm.num wire from two wires that carry numbers
          tool.halt                       end the run; the answer is the referred wire
  tier 1  tool.kb-find                    bring KB wires about the referred wire into WMem (tolerant, at most k)
  tier 2  tool.ctx-find                   bring CTXT statements about the referred wire into WMem (at most k)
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
        raise ValueError(f'{name}: not declared in a schema; declare it (tool.param wires) or give params')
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


NOT_FACTS = ['vm.', 'tool.']      # prefixes of wire types that state no fact: the machine's own, and what tools add
LOADERS = []        # (vm, wires) -> None: run by the machine when a circuit is loaded (perception)
CHECKS = []         # (vm) -> reason or None: judge a finished run without an answer key (wirevm.think)
IN_FORCE = {}       # wire type -> (vm, wire) -> reason or None: a wire of the session every answer must respect


def register_kind(name, accepts, not_a_fact=()):
    """Add a kind of parameter (the `accepts=` of a tool.param wire): accepts(vm, wire id) -> bool. A tool that
    knows a family of wire types (the reader's, say) names here the type prefixes that are not facts."""
    KINDS[name] = accepts
    NOT_FACTS.extend(p for p in not_a_fact if p not in NOT_FACTS)


def register_loader(fn):
    """Add a loader: a tool the machine runs on every circuit it loads, to add wires for what the circuit
    states. It decides nothing."""
    if fn not in LOADERS:
        LOADERS.append(fn)
    return fn


def register_check(fn):
    """Add a check: a tool that judges a finished run and gives the reason it is wrong, or None."""
    if fn not in CHECKS:
        CHECKS.append(fn)
    return fn


def register_in_force(wire_type, fn):
    """Add what a wire of this type, in force in the session, demands of an answer."""
    IN_FORCE[wire_type] = fn


def load_tools(module):
    """Import a module that registers tools, for example 'wirevm.tools.percent'."""
    return importlib.import_module(module)


load_plugin = load_tools        # the earlier name


# The tools every machine starts with. All processing lives in wirevm/tools; this module only keeps the registry.
for _module in ('wirevm.tools.core', 'wirevm.tools.perceive', 'wirevm.tools.checks'):
    load_tools(_module)


