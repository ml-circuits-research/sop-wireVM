[Specifications](../README.md) › DS11 Context

# Context: what was said before, what is in force, and the KB

> **DS11.** Built for statements in force and bounds; learned routing proposed.
> **Requirements:** [UR-20](../UR.md#ur-20-context-rules-information-preferences) · **Functions:** [FS-12](../FS.md#fs-12-context-what-was-said-and-what-is-in-force) · **Qualities:** —

## Abstract: the request, in the owner's words

> "Is the relation with the memory of the context clear, and with the different rules, information or preferences expressed in the context? (Such information can also exist in the KB.)" ([UR-20](../UR.md#ur-20-context-rules-information-preferences))

This page: what the context memory holds, how statements, rules and preferences of a session reach a problem
and act on it, how that relates to the KB, and what of this is built. Code: `VM.remember`, `VM.load`,
`VM.statement` in `wirevm/vm.py`; `tw.ctx-find` in `wirevm/twires.py`; `IN_FORCE` in `wirevm/think.py`.

## Three kinds of content

| In CTXT | Example | How it gets there | How it reaches a later problem |
| --- | --- | --- | --- |
| **Validated chains**: an answer and what it rests on | `p1.r2 vm.num value=72` with its calls and numbers | The run time, after `tw.halt` (`VM.promote`) | On request: `tw.ctx-find` |
| **Statements**: what was said without asking | "Ana is the mother of Dan." | `VM.remember(circuit)` for a turn that only states something | On request: `tw.ctx-find` |
| **What is in force**: constraints, preferences, rules for the requests that follow | "never more than 100 pencils", "I prefer whole boxes" | `VM.remember` | **By itself**: at load, the run time copies every wire in force into WMem |

Ids in CTXT carry the name of their turn (`t1.w3`), so turns do not clash.

**On request** means the model decides: `tw.ctx-find about=$w` brings whole statements that share a word with
the referred wire, the most recent first, at most k. A statement is the wires that hang together through
references: a sentence's circuit, or an answer with its chain. A single wire out of its statement would be
useless to an engine.

**By itself** means the model does not have to remember to look. A constraint that holds for every request
must not depend on a learned decision.

## How what is in force acts

| Effect | State |
| --- | --- |
| **A check in thinking.** A run that breaks a constraint in force is rejected with the reason (`think.IN_FORCE`: wire type → check). | Built and tested for one type, `vm.bound` (a limit on an answer in a unit). New types are one entry each. |
| **Wires the model sees.** They are in WMem, so they can change what the model chooses. | In WMem; not yet learned from. |
| **A preference** lowers the weight of a run in the vote instead of rejecting it; it gives way when nothing else fits. | Not built. |
| **A rule** stated in a session is given to the engine with the facts. | Not built. Rules are files the engine loads. |
| **A correction** replaces an earlier value ("no, I meant Tuesday"). | Not built. CTXT only grows. |

*Tested* (`tests/test_vm.py`, `tests/test_think.py`, `tests/test_engine.py`): a limit stated in turn 1 arrives in
turn 2 with origin `context` and rejects a run above it; a statement of turn 1 is not in WMem of turn 2 until
`tw.ctx-find` asks for it; and with the engine, "Ana is the mother of Dan." in turn 1 and "Dan is the father of
Mia. Who is the grandparent of Mia?" in turn 2 are solved by `tw.ctx-find`, `tw.deduce`, `tw.halt`, with a
proof that rests on the wires of turn 1.

## Which statements are facts, constraints, preferences?

The syntax layer does not say. The semantic-goal layer of soplang-nlu does: the type of its wire says what a
later stage must do with it. The machine is that later stage.

| semantic-goal type | Its own definition | Where it goes here |
| --- | --- | --- |
| `info` | to keep in mind | CTXT, a statement |
| `profile` | a fact about the speaker, kept for the whole session | CTXT, a statement; a candidate for a personal KB |
| `constraint` | a rule that stays in force until another replaces it | CTXT, in force, a check |
| `preference` | a soft constraint, used to rank, broken if nothing else fits | CTXT, in force, a weight |
| `correction` | replaces an earlier value | changes CTXT |
| `query`, `task` | to find, to do | a problem for the machine |

So the two layers have two jobs: **syntax circuits feed the reasoning; the semantic-goal type routes a turn
into memory.** The second is not wired: the adapter reads syntax only. soplang-nlu reports the goal type right
for 83.9% of its 300 gold turns.

> **Revision, 2026-12-13.** The route now proposed does not depend on the semantic-goal reader: a turn is lifted
> inside the machine by small steps (`tw.prefer`, `tw.ask`, `tw.fact`), which write `m.prefer`, `m.ask` and `m.fact`
> wires with the same roles and type names ([Meaning in memory](DS28-meaning.md)). The table above stays as the
> mapping of types; the types in force would then include `m.prefer`.

## CTXT and the KB: the same wires, another scope

| | WMem | CTXT | KB |
| --- | --- | --- | --- |
| Scope | this problem | this session, this user | everyone |
| Written by | TWires | the run time | importers |
| Read by the model | all of it | through `tw.ctx-find`, and what is in force by itself | through `tw.kb-find`, bounded |
| When two wires disagree | wins | wins over the KB | gives way |

The same kind of wire can live in either place. A rule or a preference in the KB is general knowledge ("a dozen
is 12", a company policy); the same in CTXT is this user's and this session's. The intended order is that the
narrower scope wins and that a session never changes the KB; what should outlive the session (a profile, a
standing preference) is written to a KB of the user's own, read through the same interface.

**This order is a design, not code.** Today both lookups bring wires and nothing settles a disagreement
between them.

## Open, for the owner to decide

1. Should an engine see CTXT directly? Now it sees WMem only, so that every premise of a proof was brought by
   a call that is in the trace.
2. Who settles a disagreement between a session statement and a KB wire: the lookup (by hiding the KB wire), a
   rule in the engine, or the model?
3. How does a rule said in words become a rule the engine runs? It needs the semantic layer and a set of rule
   shapes; it is the hardest of the three.
