[Specifications](../README.md) › DS01 The machine

# The machine

> **DS01.** Built and tested.
> **Requirements:** [UR-03](../UR.md#ur-03-three-memories-kb-ctxt-wmem), [UR-11](../UR.md#ur-11-wmem-append-only-with-provenance), [UR-01](../UR.md#ur-01-a-self-learning-problem-solving-system), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire), [UR-17](../UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm) · **Functions:** [FS-01](../FS.md#fs-01-a-virtual-machine-with-three-memories), [FS-04](../FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire) · **Qualities:** [NFS-07](../NFS.md#nfs-07-everything-in-memory-can-be-traced-to-where-it-came-from)

## Abstract: the request, in the owner's words

> "A virtual machine with three memories: KB (long-term memory), CTXT (context) and WMem (working memory)." ([UR-03](../UR.md#ur-03-three-memories-kb-ctxt-wmem))

> "WMem is append-only, with provenance; promotion to CTXT is done deterministically by the run time." ([UR-11](../UR.md#ur-11-wmem-append-only-with-provenance))

This page: the state of the virtual machine, its loop, and what the run time does without the model.
Code: `wirevm/vm.py`. The machine holds no processing of its own: what computes, looks up, perceives or
judges is a tool ([Core and tools](DS30-core-and-tools.md)).

## State: three memories

| Memory | Holds | Size | Who writes it |
| --- | --- | --- | --- |
| **KB**, long-term | General and domain knowledge as wires, imported from ontologies and databases | Thousands to billions | Importers, offline. Read-only during a problem. |
| **CTXT**, context | What the session established: answers with what they rest on, statements, and what is in force (constraints, preferences) | Hundreds to thousands | The run time, by fixed rules ([Context](DS11-context.md)) |
| **WMem**, working | The wires of the problem (from soplang-nlu), wires brought from KB and CTXT, wires derived by TWires | Tens to a few hundred | TWires |

The model sees WMem only. KB and CTXT reach it through TWires that bring a bounded number of wires.

## The loop

```text
load      the circuit of the problem enters WMem; every number word of a nominal also becomes a vm.num wire;
          what is in force in the session (constraints, preferences) is copied from CTXT into WMem
repeat    the model picks one call among those the machine would accept:  (TWire, references into WMem)
          the machine executes it: wires are added to WMem; the call is appended to the trace
until     tool.halt, or the step limit, or the model abstains (no call is likely enough)
promote   the answer and everything it rests on are copied into CTXT
```

A call is a wire: `@t3 tool.add a=$q1 b=$r1`. Its parameters are **references only**. The model never writes a
string or a number: it chooses a TWire and points at wires. This closes the action space: at every step the
valid calls can be listed from the typed signatures (`VM.check`), and the model ranks that list.

## Decisions taken, and why

| Decision | Reason |
| --- | --- |
| **WMem only grows during a problem.** No TWire of the minimal set removes a wire. | The model should learn to reason before it learns to manage memory. A removal has no effect on the answer, so nothing in a solution says when to remove: no training signal. The step limit and the bound k on every lookup keep WMem small. |
| **The run time promotes into CTXT, not the model.** After `tool.halt`, the answer wire and the wires and calls it was derived from go to CTXT, with the problem's name in front of their ids (`p1.r2`). | Same reason; and a fixed rule makes CTXT hold only validated chains. A later problem of the session reaches them with `tool.ctx-find`. |
| **Every wire keeps where it came from.** A derived wire names its call (`by=$t3`); the machine records for every wire the call that brought it (`VM.origin`); `VM.support(id)` gives the whole chain. | A trace can be checked, replayed and shown. Promotion and later credit assignment both need it. |
| **A refused call changes nothing, and a machine can be forked.** | The model, the search and the thinking loop try calls and variants safely (`VM.fork`). |
| **The numbers of the text are lifted at load**, by a loader (a tool the machine runs on every circuit: `wirevm/tools/perceive.py`): `@q1 vm.num value=48 of=$w3 unit="clips"`. | Finding number words is perception, not a decision. The unit is the head of the nominal. |
| **Manual memory TWires exist as a tool module** (`tool.drop`, `tool.save`), off by default. | For the later experiment with a small WMem capacity; see [TWires](DS02-twires.md#left-out-on-purpose). |

## One run, in full

The first GSM8K problem, cut to the two facts it needs. The circuit follows the syntax schema of soplang-nlu.

```sop
@w1 syntax.clause form=declarative verb="sold" subject=$w2 complement=$w3
@w2 syntax.nominal head="Natalia"
@w3 syntax.nominal dependent="48" head="clips"
@w4 syntax.clause form=declarative verb="sold" subject=$w5 complement=$w6
@w5 syntax.nominal head="she"
@w6 syntax.nominal dependent="half" dependent="as" dependent="many" head="clips"
@q1 vm.num value=48 of=$w3 unit="clips"          # lifted at load
@k.half k.number word="half" value=0.5           # brought by t1 from the KB
@r1 vm.num value=24 by=$t2
@r2 vm.num value=72 by=$t3
@t1 tool.kb-find about=$w6
@t2 tool.mul a=$q1 b=$k.half
@t3 tool.add a=$q1 b=$r1
@t4 tool.halt answer=$r2
```

The problem, the trace and the derived wires are one circuit (`VM.circuit()`). This run is the test
`test_trace_with_kb` in `tests/test_vm.py`.

## Where it stands in SOP Lang

- The wires the machine writes are declared in `schemas/wirevm.sop` with `core.type` and `core.slot`.
  *Checked:* sopworld (soplang-words-lib 0.250.0, commit 5384940) loads the file, accepts the run above as
  facts, and refuses a call that refers to no wire (`dangling-ref`) or has an undeclared parameter
  (`unknown-key`): `node tools/check-with-sopworld.mjs <soplang-words-lib>`.
- A TWire corresponds to a sopworld **action** with a host function (`core.action name=… fn=…`): a named
  operation that reads wires and tells new ones in one transaction. *Checked:* the same script runs
  `tool.mul` and `tool.add` as actions of a world and gets 72.
- This repository keeps its own small machine in Python because the learning loop needs many thousands of
  short runs per second next to the model. Hosting the machine on sopworld (rules, denies, undo, catalogs)
  is an option once the TWire set is stable; the contracts are written so that it stays possible.

## Limits of this version

- One problem at a time; the session is the shared `ctxt` dictionary passed to `VM`.
- An answer is a number, a head word or one fact wire. Lists and circuits as answers are later work.
- No rules run inside the machine. A rule engine is a TWire ([Engines](DS09-engines.md)).
- The model's one-call-per-step run is the fast path; trying variants and checking them is
  [Thinking](DS10-thinking.md).
