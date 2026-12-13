[Specifications](../README.md) › DS30 Core and tools

# The core and the tools: where code may live, and where the syntax comes from

> **DS30.** Built; enforced by `tests/test_architecture.py`; one documented departure, the encoder of the baseline model.
> **Requirements:** [UR-45](../UR.md#ur-45-the-syntactic-analysis-comes-from-outside), [UR-46](../UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded), [UR-06](../UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible), [UR-02](../UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu), [UR-19](../UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) · **Functions:** [FS-03](../FS.md#fs-03-a-minimal-twire-set-that-can-be-extended), [FS-05](../FS.md#fs-05-reading-natural-language-into-wires), [FS-11](../FS.md#fs-11-thinking-when-the-first-try-is-not-enough), [FS-23](../FS.md#fs-23-the-core-and-the-tools) · **Qualities:** [NFS-16](../NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code)

## Abstract: the request, in the owner's words

> "Do it to the end. Make the syntactic analysis of the text come from outside, from the soplang-nlu library." ([UR-45](../UR.md#ur-45-the-syntactic-analysis-comes-from-outside))

> "Enforce that all the processing code stays in tools, apart from the logic of backtracking and of managing the VM and the querying of the trained model, so that we do not somehow hardcode the logic of solving requests: everything must come from the solving knowledge in the model and from very generic code." ([UR-46](../UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded))

This page: the two rules that bound the code, what lives on each side of them, how a text becomes a circuit
without any analysis in this repository, what was measured after the change, how the rules are enforced, and
what still departs from them.

## 1. The two rules

1. **The syntactic analysis comes from outside.** A circuit is what soplang-nlu reads from a text. No module
   of this repository writes syntax wires, and none analyses text.
2. **All processing is in tools.** The core manages the machine, searches over variants (backtracking) and
   queries the trained model. Whatever solves something is a tool, and which tool is called, on what, comes
   from the model. The core holds no logic for solving a kind of request.

## 2. What lives where

| | Module | What it does | Why it is on this side |
| --- | --- | --- | --- |
| **Core** | `wirevm/vm.py` | the three memories, loading, the menu of calls the contracts allow, executing a call, forks, provenance, promotion to CTXT | management of the machine |
| | `wirevm/twires.py` | the registry: TWires, loaders, checks, kinds of parameters; contracts checked against the schema | management of the machine |
| | `wirevm/schema.py`, `wirevm/sop.py`, `wirevm/kb.py` | contracts read from `tool.param` wires; reading and writing wires; the KB interface and stores | management of the machine |
| | `wirevm/think.py` | variants on forks, the vote, abstention, consolidation; it calls the registered checks and knows none | backtracking |
| | `wirevm/policy.py` | the model: encoding the candidates, scoring, training, the model file | querying the model |
| | `wirevm/search.py` | finding the calls of a solved problem (training side): generic over the registered TWires | self-learning, not solving |
| | `wirevm/reading.py` | carries texts to soplang-nlu and keeps the circuits that come back | carries; does not analyse |
| **Tools** | `wirevm/tools/core.py` | `tool.add`, `tool.sub`, `tool.mul`, `tool.div`, `tool.halt`, `tool.kb-find`, `tool.ctx-find` | TWires: the model calls them |
| | `wirevm/tools/percent.py`, `remainder.py`, `maximum.py`, `memory.py`, `engine.py` | more TWires: percent, remainder, maximum, `tool.drop` and `tool.save`, an engine behind `tool.deduce` | TWires |
| | `wirevm/tools/perceive.py` | a loader: a `vm.num` wire for every number a nominal states; the parameter kind `nominal` | perception: run by the machine on every circuit, decides nothing |
| | `wirevm/tools/checks.py` | checks of a finished run without an answer key (units agree, a count is whole, the answer fits the question's unit, …); what a `vm.bound` in force demands | judgement of a run: called by thinking |
| **Knowledge** | `schemas/wirevm.sop`, `schemas/tools/` | the contracts of the TWires | wires |
| | `worlds/kin/rules.sop` | the rules that read a sentence into a fact, and the rules of the domain, run by the engine | wires |
| | `schemas/teach/*.sop` | what a coding agent writes to teach a TWire: texts with slots, formulas, twins | wires |
| **Data makers** | `wirevm/toy.py`, `wirevm/teach/` | micro-world texts with answers; the teaching pipeline | make training data; write text only |

Three kinds of tool, one registry (`wirevm/twires.py`):

| Kind | Registered by | Called by | Example |
| --- | --- | --- | --- |
| TWire | `register(name, …)` with a contract in a schema | the model, one call per step | `tool.mul`, `tool.deduce` |
| loader | `register_loader(fn)` | the machine, when a circuit is loaded | numbers of nominals |
| check | `register_check(fn)`, `register_in_force(type, fn)` | thinking, on every finished run | `units_agree`, a bound in force |

A tool module is loaded by name (`load_tools('wirevm.tools.percent')`); the three modules every machine starts
with are loaded by the registry.

## 3. From text to circuit

```text
text ──► wirevm/reading.py ──► tools/read-problems.mjs ──► soplang-nlu: a strategy reads, validateSyntax accepts
                │                                                              │
                └──────── readings store ◄──────────── circuit, or none ◄──────┘
```

- **The reader** is a strategy of soplang-nlu, named by `WIREVM_READER`. Here it is `spacy-direct`: a dependency
  parse (spaCy, `en_core_web_sm`), corrected by the library's rules and written as one circuit of the syntax
  schema. It needs no trained model of soplang-nlu, so it runs on this machine. The trained readers (`brainvss`,
  `rvss`, `combvss`) are selected the same way when their models are present.
- **The check** is the library's own (`validateSyntax`): the syntax schema, and every word of the text exactly
  once. A text with no valid circuit has no circuit: nothing here repairs or replaces one.
- **The store** keeps each reading with the name of its reader. `readings/tests.jsonl.gz` holds the readings the
  tests need, so they run without Node, soplang-nlu or a parser; readings made on a machine go to
  `runs/readings/` (not in git). A text that is not stored is read when `SOPLANG_NLU_ROOT` names a checkout;
  otherwise the run stops and says so.
- **The micro-world and the teaching specs write text only.** A sentence of a spec is
  `@rem.box.1 teach.sentence of=$rem.box text="{A} has {x} {things}."`: no clause, no nominal.

What still holds literal wires, and why it is not analysis: unit tests of the machine load a few wires written
out in the test; two experiments damage or flatten circuits on purpose, to measure what structure is worth
(`experiments/e1_toy/run.py`, `structure.py`); two more build long memories to time the machine (`scaling.py`,
`fork_cost.py`).

## 4. What was measured after the change

Every experiment was run again on circuits read by soplang-nlu (`spacy-direct`), and its result file replaced.

| Experiment | Hand-written circuits (before) | Circuits read by soplang-nlu (now) |
| --- | ---: | ---: |
| Micro-world texts with a valid circuit and every number lifted, in order | — | 2,000 of 2,000 |
| E1, steps and one twin: unseen problems solved (seed 1 / seed 2) | 99.8% / 99.8% | 99.5% / 99.8% |
| E1, reference traces (upper bound) | 99.8% / 99.8% | 99.5% / 99.5% |
| E1, families left out: three of five | 0% to 2% | 0% |
| E1d, circuits against flat words | 100.0% / 99.8% against 99.0% / 99.5% | 99.8% / 99.5% against 99.0% / 99.5% |
| E4, rules never seen in training (sibling, uncle), by the engine | 100% | 100% |
| E4, arithmetic beside the engine | 100.0% / 99.6% | 99.6% / 99.6% |
| E5, thinking over the first choice, imperfect models | 2 to 7 points | 2 to 8 points |
| E6, a new TWire at 20 to 50 problems, other numbers and words | 93% to 100% | 92% to 100% |
| E6, a wording never trained on, after fine-tuning (tool.rem / tool.max) | 74.4% / 0% | 0% / 11.1% |
| G1 on GSM8K: valid circuits; problems with every digit operand lifted | 100%; 99.7% (a reader of our own that put each sentence's words in one nominal) | 7,471 of 7,473; 93.4% |

Two readings of this table. The learning loop does not depend on circuits made to suit it: with a real parse,
including its errors, the results inside trained wordings moved by a few tenths of a point. And what was weak
is weaker and now visible: an unseen wording is not solved at all, and on real questions 6.6% of problems lose
a number between the circuit and the machine, because this reader does not put every number in a nominal.
Both were hidden by circuits written next to the templates.

## 5. How the rules are enforced

`tests/test_architecture.py`:

| Test | Fails when |
| --- | --- |
| the core names no wire type of the reader | a core module mentions `syntax.` in code |
| the core registers no tool | a core module registers a TWire, a loader, a check or a kind, or imports from `wirevm/tools` |
| every tool comes from the tools package | a registered TWire, loader or check is defined elsewhere |
| nothing here writes syntax wires | a module under `wirevm/` builds a syntax wire as text |
| the circuit of a problem is a reading | a micro-world problem's circuit is not what the store returns for its text |

## 6. What still departs from the rules

| Where | What | Why it stays for now | What replaces it |
| --- | --- | --- | --- |
| `wirevm/policy.py`, the encoder of M0 | the features name keys of the syntax schema (`subject`, `complement`, `verb`, `marker`), the question's "how many", and number relations (larger, divides) | M0 is the measured baseline; its encoder is its hand-made part. A change of encoder is a change of model, to be measured, not an edit | a schema-agnostic encoder: features by walking references from a candidate's wires, key names taken from the data, relations between numbers offered by tools. It is the first part of the model experiment (D10) |
| `wirevm/tools/checks.py`, `perceive.py` | they read wires of the syntax schema | allowed: they are tools; they would be rewritten over meaning wires (`meaning.ask`, `meaning.fact`) once those exist | [Meaning in memory](DS28-meaning.md) |
| the parameter kinds `num`, `fact`, `wire` | defined in the registry, not in a schema | they are the typing of contracts, not solving | could become `tool.kind` wires |
