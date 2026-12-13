[Specifications](../README.md) › DS02 TWires

# TWires

> **DS02.** Built: seven TWires in the minimal set and five more tool modules.
> **Requirements:** [UR-04](../UR.md#ur-04-instructions-are-twires), [UR-06](../UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible), [UR-46](../UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) · **Functions:** [FS-02](../FS.md#fs-02-twires-instructions-that-are-sop-lang-wires), [FS-03](../FS.md#fs-03-a-minimal-twire-set-that-can-be-extended), [FS-24](../FS.md#fs-24-the-core-and-the-tools) · **Qualities:** [NFS-06](../NFS.md#nfs-06-the-twire-set-is-extensible)

## Abstract: the request, in the owner's words

> "The instructions are TWires: SOP Lang wires with attached semantics (code) and with parameters that are references to wires in WMem." ([UR-04](../UR.md#ur-04-instructions-are-twires))

> "Design the minimal set of TWires; the set must be extensible." ([UR-06](../UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible))

This page: what a TWire is, the minimal set chosen for validation, what was left out and why, and how to add
one. Code: the registry `wirevm/twires.py`; the TWires themselves in `wirevm/tools/` (the minimal set in
`core.py`), with the two other kinds of tool, loaders and checks ([Core and tools](DS30-core-and-tools.md)). Contracts as wires: `schemas/wirevm.sop`.

A TWire is the concept; `tool.` is the namespace of its wires: the call `@t1 tool.mul a=$q1 b=$q2`, the contract
`tool.mul`, the parameter wires `tool.param`. All namespaces: [Namespaces of wire types](../README.md#namespaces-of-wire-types).

## The contract

A TWire is an instruction written as a wire. It has:

| Part | Meaning |
| --- | --- |
| A type name | `tool.mul`. The name the model predicts. |
| Typed parameters | Declared in the schema: `core.slot` says the key holds a reference, a `tool.param` wire says what the referred wire must be (`schemas/wirevm.sop`; read by `wirevm/schema.py`; the registry takes them from there). Each is a reference to a wire of WMem, with a kind the wire must have: `num` (carries a number under `value`), `nominal`, `fact` (states something, carries no number), or `wire` (any). New kinds are added in `KINDS`. |
| A function | `run(vm, call)`: deterministic code that may add wires to WMem, read KB or CTXT, or end the run. It raises `Refused` when it cannot act; the machine then stays as it was. |
| Optional, for a TWire that only computes | `pure(a, b)`, the same computation in a finite field `fp(a, b)`, and `solve(a, target)`. The trace search uses them ([Self-learning](DS04-self-learning.md)). |

The core knows no TWire by name. Everything goes through the registry `TWIRES`.

## The minimal set

Seven TWires in three tiers. Each tier adds one mechanism and has its own experiment.

| Tier | TWire | Parameters | What it does | Why it is in the minimal set |
| --- | --- | --- | --- | --- |
| 0 | `tool.add` `tool.sub` `tool.mul` `tool.div` | `a`, `b`: num | Adds `@r vm.num value=… by=$call` | The smallest family that derives new knowledge from two wires. The calculator notes of 98.6% of GSM8K solutions use only these four operations (*measured*, E2). |
| 0 | `tool.halt` | `answer`: wire | Ends the run; the answer is the wire's number, or the wire itself for a fact | Termination must be a decision of the model. |
| 1 | `tool.kb-find` | `about`: nominal | Looks the words of the wire up in the KB, tolerantly; brings at most k wires | 65% of GSM8K solutions use a number that is neither written in digits in the question nor an earlier result ("half", "twice", "a dozen", "a week") (*measured*, E2). Without a lookup, about two thirds of real problems have no trace. |
| 2 | `tool.ctx-find` | `about`: nominal | Brings at most k CTXT statements that share a word with the wire, each whole | Reaching what earlier turns of the session said or established ([Context](DS11-context.md)). |

Tier 0 validates the loop and the learning. Tier 1 validates the KB path. Tier 2 validates the session. E1
exercises tiers 0 and 1 through learning; tier 2 is implemented and tested (`test_wmem_only_grows_and_ctxt_is_promoted`,
`test_a_fact_from_an_earlier_turn_is_found_and_used`) but not yet learned.

Beyond the minimal set, one engine TWire exists and was learned in the loop: `tool.deduce`, the rule engine
sopworld behind one instruction ([Engines](DS09-engines.md)).

## Left out on purpose

| Not in the minimal set | Why |
| --- | --- |
| `tool.drop`, `tool.save` (remove from WMem, copy to CTXT) | Memory management has no training signal while WMem is large enough, and it doubles the length of traces. They are the tool module `wirevm/tools/memory.py`, for the experiment with a small WMem capacity. |
| Free-text or numeric arguments | The model would have to generate values. Every value a call needs is a wire: a number of the text, a wire brought by a lookup, a derived wire. |
| A TWire per relation (`tool.capital-of`, …) | Relations are data. A relation is a KB wire brought into WMem and then passed as a parameter (see `tool.kb-follow` below). |
| Comparison, rounding, counting | Needed by a small share of problems; added when a class needs them, each as one registration. |

## Adding a TWire

Its contract in a schema, and one call to `register` in a module of your own. Nothing in the core changes. Teaching the
model to use it (data, fine-tuning, evaluation, benchmark examples) is a procedure with commands:
[Teaching a TWire](DS29-teaching-a-twire.md).

```sop
@tool.pct core.type of=tool.pct extends=tool.call closed=true
@tool.pct.a core.slot of=tool.pct key=a kind=ref required=true
@tool.pct.b core.slot of=tool.pct key=b kind=ref required=true
@tool.pct.a.accepts tool.param twire="tool.pct" key="a" position=1 accepts=num
@tool.pct.b.accepts tool.param twire="tool.pct" key="b" position=2 accepts=num
```

```python
# wirevm/tools/percent.py: a percent of b
from ..twires import P, register
INV100 = pow(100, P - 2, P)
register('tool.pct', None, pure=lambda a, b: a * b / 100.0, fp=lambda a, b: a * b % P * INV100 % P,
         solve=lambda a, t: 100.0 * t / a if a else None, commutative=True, tier=3)
```

```python
from wirevm.twires import load_tools
load_tools('wirevm.tools.percent')
```

*Checked* (`tests/test_search.py`, `test_a_plugin_twire_enters_the_search`): before the tool module is loaded the
search finds no one-step trace from 20 and 50 to 10; after it, it finds `tool.pct`. The type mask of the model
and the machine pick the new TWire up the same way.

Checklist for a new TWire:

1. Declare its type, its slots and a `tool.param` wire per parameter in a `.sop` schema (as in
   `schemas/wirevm.sop`; another file is added with `wirevm.schema.add_file`).
2. Register it: name and `run`; the parameters come from the schema. Raise `Refused` instead of acting partly.
3. If it computes a value, give `pure` and `fp`, so that the search can use it and the anti-shortcut check
   can tell its traces apart; give `solve` when the computation can be inverted.
4. Keep its output bounded: at most k wires per call.
5. Add a test, and a problem family that needs it.

## Candidates, in the order they are likely to be needed

| TWire | Meaning | Needs |
| --- | --- | --- |
| `tool.kb-follow from=$entity rel=$relation` | The KB wires that tie the entity by the relation; the relation is itself a wire in WMem | Multi-hop KB questions |
| `tool.cmp a=$x b=$y` | A wire that says which is larger | Comparisons, argmax |
| `tool.unify a=$n1 b=$n2` | A wire that says two nominals name one thing | References across sentences |
| `tool.deduce about=$w` | **Built** (`wirevm/tools/engine.py`): hands WMem to a rule engine, brings back what it derived about the wire, with proofs | Logic problems; any rule base |
| `tool.solve about=$w` | The same pattern with a solver (Z3, a linear solver) | Algebra, constraints |
| Macro TWires | A frequent sub-trace named as one TWire | Found by compression of traces ([Self-learning](DS04-self-learning.md#later-new-twires-from-traces)) |

A TWire with complicated meaning costs the model nothing more than a simple one: it is one more row among the
candidates. It costs the search more only if it is not `pure`.
