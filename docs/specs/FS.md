[Specifications](README.md) › Functional specification

# Functional specification (FS)

What the system does, item by item: each function answers user requirements and is designed in the design
specifications named. **State** says whether it is built, measured or only proposed; **Verified by** names
the tests or the experiment. Qualities (scale, speed, cost of data) are in the
[non-functional specification](NFS.md).

## FS-01 A virtual machine with three memories

The machine holds three memories: KB (long-term), CTXT (context) and WMem (working memory). WMem is append-only and every wire records where it came from; the run time, not the model, promotes results to CTXT.

| | |
| --- | --- |
| Requirements | [UR-01](UR.md#ur-01-a-self-learning-problem-solving-system), [UR-03](UR.md#ur-03-three-memories-kb-ctxt-wmem), [UR-11](UR.md#ur-11-wmem-append-only-with-provenance) |
| Design | [DS01](DS/DS01-machine.md) The machine |
| State | Built |
| Verified by | `tests/test_vm.py` |

## FS-02 TWires: instructions that are SOP Lang wires

An instruction is a TWire: an SOP Lang wire with attached semantics (code) and with parameters that are references to wires in WMem. Its contract is declared in the schema (`tool.param` wires); a call that does not fit the contract is refused.

| | |
| --- | --- |
| Requirements | [UR-04](UR.md#ur-04-instructions-are-twires) |
| Design | [DS02](DS/DS02-twires.md) TWires, [DS14](DS/DS14-sop-and-the-model.md) SOP Lang and the model |
| State | Built |
| Verified by | `tests/test_vm.py`; `schemas/wirevm.sop` loads in the SOP Lang engine |

## FS-03 A minimal TWire set that can be extended

Seven TWires validate the loop: `tool.add`, `tool.sub`, `tool.mul`, `tool.div`, `tool.halt`, `tool.kb-find`, `tool.ctx-find`. A new TWire is a contract and one registration in a module of its own; nothing in the core changes.

| | |
| --- | --- |
| Requirements | [UR-06](UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible) |
| Design | [DS02](DS/DS02-twires.md) TWires, [DS30](DS/DS30-core-and-tools.md) Core and tools |
| State | Built |
| Verified by | tool modules `percent`, `memory`, `engine`, `remainder`, `maximum` in `wirevm/tools/` |

## FS-04 The loop: predict the next TWire, execute it, repeat until a termination TWire

At each step the machine lists the calls that its contracts allow (typed parameters, each a reference to a wire in WMem); a model ranks them; the machine executes the first; this repeats until `tool.halt`. The parameters of a call are chosen from this list: no LLM takes part.

| | |
| --- | --- |
| Requirements | [UR-05](UR.md#ur-05-a-model-predicts-the-next-twire), [UR-17](UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm) |
| Design | [DS01](DS/DS01-machine.md) The machine, [DS05](DS/DS05-model.md) The model, [DS13](../../archive/docs/specs/DS/DS13-solving.md) How solving works, [DS16](DS/DS16-why-this-call.md) Why this call, [DS32](DS/DS32-three-architectures.md) Three architectures |
| State | Built, measured (E1 with M0; E8 with the generic model) |
| Verified by | `tests/test_model.py`, `experiments/e8_architectures/` |

## FS-05 Reading natural language into wires

Text is formalised by the syntactic analysis of soplang-nlu into SOP Lang syntax wires. `wirevm/reading.py` carries texts to the library and keeps the circuits that come back; nothing in this repository writes syntax wires or analyses text. A loader then adds a wire for every quantity a circuit states.

| | |
| --- | --- |
| Requirements | [UR-02](UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu), [UR-45](UR.md#ur-45-the-syntactic-analysis-comes-from-outside) |
| Design | [DS03](DS/DS03-adapter.md) The adapter, [DS30](DS/DS30-core-and-tools.md) Core and tools |
| State | Built. Measured with the `spacy-direct` strategy of soplang-nlu: every micro-world text read (2,000 of 2,000), its numbers in order; on GSM8K, 7,471 of 7,473 questions with a valid circuit and every digit operand lifted in 93.4% of problems (gate G1 asks for 95%). See DS34 for separate rVSS and brainVSS measurements |
| Verified by | `tests/test_architecture.py`, `experiments/g1_reader/` |

## FS-06 Finding the TWire steps of a solved problem

Given (problem, solution), a search finds the TWire steps. It is not blind: arguments are typed, equivalent results are merged, and shortcuts are excluded by the steps of the solution and by twin problems with other numbers.

| | |
| --- | --- |
| Requirements | [UR-07](UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-12](UR.md#ur-12-no-blind-search) |
| Design | [DS04](DS/DS04-self-learning.md) Self-learning |
| State | Built, measured (E1, E2) |
| Verified by | `tests/test_search.py`, `experiments/e2_gsm8k_traces/` |

## FS-07 Training the model on verified steps

Only traces that replay to the solution become training examples. The model (`wirevm/model.py`) looks at whole wires as vectors, knows no key or wire type, and trains on a CPU in about two minutes on the shared dataset. The first model, M0, with hand-written hints, is archived.

| | |
| --- | --- |
| Requirements | [UR-07](UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-16](UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm) |
| Design | [DS05](DS/DS05-model.md) The model, [DS12](DS/DS12-training.md) How training works, [DS15](DS/DS15-model-in-sop-terms.md) The model in SOP terms, [DS32](DS/DS32-three-architectures.md) Three architectures |
| State | Built and measured (E8); M0 archived |
| Verified by | `tests/test_model.py`, `experiments/e8_architectures/` |

## FS-08 The KB is read by TWires, and lookup is tolerant

Searches in the KB and in the context are TWires (`tool.kb-find`, `tool.ctx-find`; `tool.kb-follow` proposed). Lookup is tolerant of wording: exact, normal form, near, with a place for a semantic stage.

| | |
| --- | --- |
| Requirements | [UR-09](UR.md#ur-09-a-kb-of-millions-or-billions-of-wires), [UR-13](UR.md#ur-13-tolerant-kb-lookup), [UR-27](UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching) |
| Design | [DS06](DS/DS06-kb.md) The knowledge base, [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md) Memory in practice |
| State | Built, measured (E3); the semantic stage and `tool.kb-follow` proposed |
| Verified by | `experiments/e3_kb_lookup/` |

## FS-09 Importing knowledge from ontologies and public sources, without LLMs

Importers turn RDF, the Wikidata property vocabulary and the knowledge worlds into wires. A source is described by mapping wires (`kb.map`), not by code, so that an import is natural and simple to do.

| | |
| --- | --- |
| Requirements | [UR-37](UR.md#ur-37-the-kb-analysed-in-depth), [UR-38](UR.md#ur-38-import-tools-that-are-natural-and-simple-to-use), [UR-40](UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main) |
| Design | [DS25](../../archive/docs/specs/DS/DS25-knowledge.md) Knowledge, [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) Brought over from goal-to-tool |
| State | Importers built and tested; one mapping measured on GSM8K; not yet connected to `tool.kb-find` at scale |
| Verified by | `tests/test_import.py`, `tests/js/` |

## FS-10 Instructions that call an engine

A rule engine, a solver or a query engine is one instruction: the TWire passes wires in and gets facts with proofs back. The composition of rules happens inside the engine, not in the model.

| | |
| --- | --- |
| Requirements | [UR-18](UR.md#ur-18-instructions-that-call-an-engine-prolog-z3), [UR-15](UR.md#ur-15-discovering-combinations-hundreds-of-tools) |
| Design | [DS09](DS/DS09-engines.md) Engines, [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md) Scale and kinds of thinking, [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) Brought over from goal-to-tool |
| State | Built and measured for one rule engine (E4); 60 reasoning tools brought over, not yet wired |
| Verified by | `tests/test_engine.py`, `experiments/e4_engine/` |

## FS-11 Thinking when the first try is not enough

The machine looks for variants, votes, abstains when the support is low, and can consolidate what held. No check written by hand judges a run; only constraints said in the session do. Without a check, going back adds nothing (E8).

| | |
| --- | --- |
| Requirements | [UR-19](UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) |
| Design | [DS10](DS/DS10-thinking.md) Thinking, [DS30](DS/DS30-core-and-tools.md) Core and tools |
| State | Built, measured (E5) |
| Verified by | `tests/test_think.py`, `experiments/e5_think/` |

## FS-12 Context: what was said and what is in force

Rules, information and preferences expressed in the context are kept in CTXT, loaded when in force, and applied as bounds and checks; the same kinds of statements can come from the KB.

| | |
| --- | --- |
| Requirements | [UR-20](UR.md#ur-20-context-rules-information-preferences) |
| Design | [DS11](DS/DS11-context.md) Context |
| State | Built for statements in force and bounds; lifting a turn by meaning steps proposed |
| Verified by | `tests/test_vm.py`, `tests/test_think.py` |

## FS-13 Working memory in practice

Populating WMem from the context and from the KB; taking wires that are not relevant out of the menu; going back (forks, layers); saving to the context.

| | |
| --- | --- |
| Requirements | [UR-27](UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching) |
| Design | [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md) Memory in practice |
| State | `tool.drop`, `tool.save` and forks built (E1f); layers proposed |
| Verified by | `wirevm/tools/memory.py` |

## FS-14 The order of facts in time

Events and their order are explicit wires; TWires create them and query them.

| | |
| --- | --- |
| Requirements | [UR-28](UR.md#ur-28-sequences-of-facts-in-time) |
| Design | [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md) Narratives and documents |
| State | Proposed; contracts accepted by the SOP Lang engine |
| Verified by | `schemas/proposed/narrative.sop` |

## FS-15 Ingesting a large document or a book

A document is read in parts, summarised, and kept as a hierarchy that can be searched.

| | |
| --- | --- |
| Requirements | [UR-29](UR.md#ur-29-ingesting-a-large-document-a-book) |
| Design | [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md) Memory in practice, [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md) Narratives and documents, [DS21](../../archive/docs/specs/DS/DS21-related-work.md) Related work |
| State | Proposed |
| Verified by | — |

## FS-16 Summaries, stories, text out of memory, the structure of documents

TWires summarise, compose stories and documents from wires (document, title, chapter, paragraph) and take text out of WMem. The system is disciplined about plan, structure and grounding; the fluency can be left to an LLM.

| | |
| --- | --- |
| Requirements | [UR-30](UR.md#ur-30-summaries-stories-text-out-of-wmem-the-structure-of-documents), [UR-32](UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms) |
| Design | [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md) Narratives and documents |
| State | Proposed; to be built over the composer of the SOP Lang library |
| Verified by | `schemas/proposed/narrative.sop` |

## FS-17 Hierarchical decomposition into subproblems

TWires split a goal, solve each part in an isolated child machine with its own WMem and local checks, and compose the results. The initial WMem of a child is declared, pulled when needed, or selected.

| | |
| --- | --- |
| Requirements | [UR-35](UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning), [UR-36](UR.md#ur-36-tools-that-isolate-subproblems-and-the-initial-wmem-of-each) |
| Design | [DS24](../../archive/docs/specs/DS/DS24-decomposition.md) Decomposition |
| State | Proposed; contracts accepted by the SOP Lang engine; the arithmetic of reliability simulated |
| Verified by | `schemas/proposed/decomposition.sop`, `experiments/e1_toy/decomposition_math.py` |

## FS-18 More semantics in memory, step by step

TWires link pronouns and linking words, and lift syntax wires to statements, preferences and goals; the syntax wires they stand for leave the menu. The machine can then answer questions about a text: what something refers to, what is asked.

| | |
| --- | --- |
| Requirements | [UR-41](UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals) |
| Design | [DS28](../../archive/docs/specs/DS/DS28-meaning.md) Meaning in memory |
| State | Proposed; contracts accepted by the SOP Lang engine |
| Verified by | `schemas/proposed/meaning.sop` |

## FS-19 Teaching the system to use a new tool

A skill and a pipeline: a coding agent writes the tool and a small spec of templates; commands generate the data, verify it, fine-tune the existing model and add verified examples to the benchmark.

| | |
| --- | --- |
| Requirements | [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools) |
| Design | [DS29](DS/DS29-teaching-a-twire.md) Teaching a TWire |
| State | Built, measured (E6), for TWires with two number parameters |
| Verified by | `tests/test_teach.py`, `experiments/e6_teach/` |

## FS-20 Training on many types of tasks and on their combination

One recipe for any task whose solutions give steps; converters from datasets of step-by-step thinking to TWire traces; labels made symbolically, by search, on CPU.

| | |
| --- | --- |
| Requirements | [UR-33](UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination), [UR-34](UR.md#ur-34-datasets-of-step-by-step-thinking), [UR-15](UR.md#ur-15-discovering-combinations-hundreds-of-tools) |
| Design | [DS22](../../archive/docs/specs/DS/DS22-training-across-tasks.md) Training across tasks, [DS23](../../archive/docs/specs/DS/DS23-step-datasets.md) Step-by-step datasets |
| State | Recipe specified; a converter for GSM8K and an audit of FinQA exist |
| Verified by | `experiments/e2_gsm8k_traces/`, `tools/datasets/` |

## FS-21 Saying why a call was chosen

For any call the machine can show on what basis it was chosen (the facts and their weights), and for any result what it rests on (provenance).

| | |
| --- | --- |
| Requirements | [UR-23](UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors), [UR-22](UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values), [UR-21](UR.md#ur-21-training-and-operation-explained-for-programmers) |
| Design | [DS15](DS/DS15-model-in-sop-terms.md) The model in SOP terms, [DS16](DS/DS16-why-this-call.md) Why this call |
| State | Built for M0 (archived); for the generic model only provenance (`vm.support`) is built |
| Verified by | `vm.support`; `experiments/e1_toy/why.py` (M0) |

## FS-22 Fail-fast gates and the experiments that decide

Gates G1 to G4 say what would invalidate the idea; a list of experiments (D1 to D11) says what to run at the beginning where there are several choices. Each is a script with a result file.

| | |
| --- | --- |
| Requirements | [UR-10](UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible), [UR-14](UR.md#ur-14-validate-small-design-for-large), [UR-08](UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark), [UR-42](UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices), [UR-39](UR.md#ur-39-what-would-prevent-an-iteration-of-implementation) |
| Design | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md) Feasibility, [DS08](../../archive/docs/specs/DS/DS08-plan.md) Plan, [DS26](../../archive/docs/specs/DS/DS26-blockers.md) What blocks an iteration |
| State | E1 to E6 run on circuits read by soplang-nlu; G1 run with one reader; G2 to G4 not run |
| Verified by | `experiments/` |

## FS-23 The next call as the nearest legal VSA point

Every wire and every call is turned into a point by a generic encoder that knows no wire type and no key; a learned model predicts a point, step by step or as a whole plan from the problem as read, and the machine executes the legal call nearest to it.

| | |
| --- | --- |
| Requirements | [UR-48](UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-05](UR.md#ur-05-a-model-predicts-the-next-twire), [UR-46](UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) |
| Design | [DS31](DS/DS31-vsa-points.md) VSA points, [DS05](DS/DS05-model.md) The model |
| State | Built: the machine's model since 2026-12-14 (E7 against M0, E8 on five kinds of task) |
| Verified by | `wirevm/model.py`, `tests/test_model.py`, `experiments/e7_vsa/`, `experiments/e8_architectures/` |

## FS-24 One shared, verified dataset

Five kinds of task (arithmetic, lookups, remainders, comparisons, deductions) are built once into one file with fixed parts (train, test, held out); every label is a sequence of calls verified by running it; the file is checked against its manifest when read. Every architecture reads the same file.

| | |
| --- | --- |
| Requirements | [UR-49](UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data), [UR-33](UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination), [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools) |
| Design | [DS32](DS/DS32-three-architectures.md) Three architectures |
| State | Built (`datasets/mix-v1`, 2,837 rows) |
| Verified by | `wirevm/datasets.py`, `datasets/mix-v1.json` |

## FS-25 Three architectures: Search, Step, Plan

Search chooses the next call and can go back and try others; Step chooses the next call and never goes back; Plan decides every call from the problem as read. Search and Step share one model; Plan has a model of the same size that looks at the initial state and the step number.

| | |
| --- | --- |
| Requirements | [UR-49](UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data), [UR-48](UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-05](UR.md#ur-05-a-model-predicts-the-next-twire), [UR-19](UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) |
| Design | [DS32](DS/DS32-three-architectures.md) Three architectures, [DS31](DS/DS31-vsa-points.md) VSA points, [DS10](DS/DS10-thinking.md) Thinking |
| State | Built and measured (E8) |
| Verified by | `experiments/e8_architectures/` |

## FS-26 Text-to-text data read by soplang-nlu

Any corpus is cut into sentences and read by soplang-nlu; rows of four tasks (realise a circuit, a text as a sequence of circuits, the next sentence, a worked solution with its tool calls) are built with the discipline of the shared dataset: parts fixed by a hash of the text, a manifest with sources, licences and a SHA-256. Wires and texts become tokens and come back exactly.

| | |
| --- | --- |
| Requirements | [UR-50](UR.md#ur-50-text-out-as-a-pure-llm-syntax-wires-in-syntax-wires-out-beside-the-tool-wires), [UR-45](UR.md#ur-45-the-syntactic-analysis-comes-from-outside), [UR-51](UR.md#ur-51-a-small-assistant-general-simple-talk-from-a-base-model-the-domain-from-tools-in-a-browser) |
| Design | [DS33](../../archive/docs/specs/DS/DS33-text-out.md) Text out |
| State | Built (`datasets/text-v1`, 78,368 rows from GSM8K; conversations: SODA, smol-smoltalk on the DGX Spark) |
| Verified by | `tests/test_wireseq.py`, `wirevm/textdata.py` |

## FS-27 A model that writes syntax wires and text

A sequence model reads the input wires and writes output wires (syntax wires and tool calls) or text, token by token; what it writes is turned back into wires, and every malformed piece is named. A realiser of the same kind turns a circuit back into its words. Every written sentence can be checked by reading it again with soplang-nlu.

| | |
| --- | --- |
| Requirements | [UR-50](UR.md#ur-50-text-out-as-a-pure-llm-syntax-wires-in-syntax-wires-out-beside-the-tool-wires), [UR-05](UR.md#ur-05-a-model-predicts-the-next-twire), [UR-51](UR.md#ur-51-a-small-assistant-general-simple-talk-from-a-base-model-the-domain-from-tools-in-a-browser), [UR-52](UR.md#ur-52-language-first-then-tools-on-the-same-model-a-25m-model-estimates-per-strategy), [UR-53](UR.md#ur-53-where-a-word-gets-its-meaning-keeping-fluency-when-fine-tuning-on-tools) |
| Design | [DS33](../../archive/docs/specs/DS/DS33-text-out.md) Text out, [DS31](DS/DS31-vsa-points.md) VSA points |
| State | Built, with fine-tuning from a base model; smoke-tested on CPU and compared in the Spark pilot. FS-29 covers point prediction |
| Verified by | `wirevm/wirelm.py`, `spark/` |

## FS-28 The core and the tools

All the processing code is in tools (`wirevm/tools/`): TWires that the model calls, loaders that the machine runs on every circuit, checks that thinking calls. The core only manages the machine, searches over variants (backtracking) and queries the trained model; it holds no logic for solving a kind of request.

| | |
| --- | --- |
| Requirements | [UR-46](UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) |
| Design | [DS30](DS/DS30-core-and-tools.md) Core and tools, [DS02](DS/DS02-twires.md) TWires |
| State | Built and enforced by a test |
| Verified by | `tests/test_architecture.py` |

## FS-29 Dialogue through VSA points

Formalize through soplang-nlu. Train wireVSS and circuitVSS from sequences of points. Compare searchVSS
using the same wire predictor with several candidate paths. Recover circuits, realize them through decodeNL
and test subsequent turns. Decode novel wires and circuits from fields, including ordered repeated keys and typed references.
The decoder can access schema declarations, literal atoms and the current session. Keep whole-wire
and whole-circuit retrieval only as historical controls. Distinguish representation loss, literal
coverage, model errors and fluency.

| | |
| --- | --- |
| Requirements | UR-45, UR-48, UR-50 through UR-53, [UR-55](UR.md#ur-55-chat-through-points) |
| Design | [DS34](../../archive/docs/specs/DS/DS34-chat.md), [DS35](../../archive/docs/specs/DS/DS35-assistant.md) |
| State | First experiments measured. Free dialogue remains unreliable. |
| Verified by | `tests/test_chat.py`, `tests/test_assistant.py`, `experiments/e9_text/`, `experiments/e10_chat/` and [Spark commands](../../archive/spark/README.md) |

## FS-30 Dialogue planning

[UR-56](UR.md#ur-56-dialogue-through-tools) · [DS36](../../archive/docs/specs/DS/DS36-dialogue.md)

Read each turn with soplang-nlu. Bind each circuit to its speaker, addressee
and order. Learn the next contract-compatible call from executed examples.
Recompute choices after execution. Preserve versions of facts and their
origins. Render verified output circuits with decodeNL. Score source selection,
the complete dialogue and the rendering separately. E42 integrates memory,
reply selection and read-only catalog queries under toolVSS. Long-document attribution, general dialogue and browser deployment
remain open.
