[Specifications](README.md) › Non-functional specification

# Non-functional specification (NFS)

The qualities the system must have: scale, speed, the cost of training data, traceability, how it is
documented. Each item gives a criterion that can be checked and what was measured so far; "not measured"
is said where it is so. What the system does is in the [functional specification](FS.md).

## NFS-01 The KB scales to millions or billions of wires

Storage and lookup must not depend on the size of the KB; the open risk is choosing the right wire among many.

| | |
| --- | --- |
| Requirements | [UR-09](UR.md#ur-09-a-kb-of-millions-or-billions-of-wires), [UR-37](UR.md#ur-37-the-kb-analysed-in-depth) |
| Criterion | The time of a bounded lookup does not grow with the KB; recall at k does not fall as the KB grows. |
| Measured | E3: about 32 microseconds per lookup at 100 thousand and at 5 million wires. YAGO 4.6 was imported in full by the importer now in this repository (534 million wires, 37 GB). Recall on a large KB: not measured (gate G4). |
| Design | [DS06](DS/DS06-kb.md) The knowledge base, [DS25](../../archive/docs/specs/DS/DS25-knowledge.md) Knowledge |

## NFS-02 A step stays fast with more tools and more working memory

More tools and more wires make a step slower; the cost must stay small and its growth known.

| | |
| --- | --- |
| Requirements | [UR-26](UR.md#ur-26-how-many-tools-and-how-fast), [UR-27](UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching) |
| Criterion | Under 5 ms per step at 256 TWires. |
| Measured | E1e: 65 calls in 0.6 ms; 201,280 calls (256 TWires, 40 numbers) in 235 ms, so a menu in two stages is needed (D5). E1f: a fork costs 1 microsecond at 50 wires, 1.9 ms at 50 thousand. |
| Design | [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md) Scale and kinds of thinking, [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md) Memory in practice |

## NFS-03 A small, fast, efficient model; no LLM at run time

The model that chooses the next TWire is small; it need not be an LLM, and the parameters of a call are chosen without one.

| | |
| --- | --- |
| Requirements | [UR-16](UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm), [UR-17](UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm) |
| Criterion | The model trains and runs on a CPU. |
| Measured | The generic model: about 260,000 numbers (1,024 components, 128 hidden units); trains in about two minutes on 3,463 steps, solves a problem in 17 ms (E8). |
| Design | [DS05](DS/DS05-model.md) The model, [DS16](DS/DS16-why-this-call.md) Why this call |

## NFS-04 Training data of quality, cheap and fast, on CPU

Labels are made symbolically, by searches, on CPU. LLMs are allowed to help, by proposing; they do not label.

| | |
| --- | --- |
| Requirements | [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools), [UR-33](UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination) |
| Criterion | No LLM call in the data pipeline; every example verified by replay. |
| Measured | E6: no LLM call; 20 data gates; about two minutes on one core for a new TWire, and about half a minute more to read its texts the first time. |
| Design | [DS04](DS/DS04-self-learning.md) Self-learning, [DS22](../../archive/docs/specs/DS/DS22-training-across-tasks.md) Training across tasks, [DS29](DS/DS29-teaching-a-twire.md) Teaching a TWire |

## NFS-05 Hundreds of examples for a new tool, not tens of thousands

From a few examples and templates written by a coding agent, the rest of the data is generated; a new tool needs hundreds of examples at most.

| | |
| --- | --- |
| Requirements | [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools), [UR-15](UR.md#ur-15-discovering-combinations-hundreds-of-tools) |
| Criterion | 95% of held-out problems of the new tool solved with at most a few hundred examples, and nothing lost on the old tasks. |
| Measured | E6: 20 to 50 problems reach 92% to 100% on other numbers and other words; on a wording never trained on, 0% and 11% after fine-tuning, and more examples do not help. E1b: 5 to 20 examples for a new combination of known steps. |
| Design | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md) Feasibility, [DS29](DS/DS29-teaching-a-twire.md) Teaching a TWire |

## NFS-06 The TWire set is extensible

A new TWire is added without changing the core.

| | |
| --- | --- |
| Requirements | [UR-06](UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible), [UR-18](UR.md#ur-18-instructions-that-call-an-engine-prolog-z3) |
| Criterion | A contract and one registration. |
| Measured | Five tool modules beyond the minimal set: percent, memory, engine, remainder, maximum. |
| Design | [DS02](DS/DS02-twires.md) TWires, [DS09](DS/DS09-engines.md) Engines |

## NFS-07 Everything in memory can be traced to where it came from

WMem is append-only, with provenance; what was refused leaves no trace in memory.

| | |
| --- | --- |
| Requirements | [UR-11](UR.md#ur-11-wmem-append-only-with-provenance) |
| Criterion | Each result names the call that made it; a refused call restores the previous state. |
| Measured | `tests/test_vm.py`. |
| Design | [DS01](DS/DS01-machine.md) The machine |

## NFS-08 Reliability does not drop on long problems

The model is vulnerable on very long problems; reliability must come from local checks, with decomposition and thinking.

| | |
| --- | --- |
| Requirements | [UR-35](UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning), [UR-19](UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) |
| Criterion | Decomposed solving with local checks is clearly above flat solving on problems of 8 to 16 steps. |
| Measured | Not measured (D3). The arithmetic of error accumulation is simulated; thinking adds 2 to 8 points and answers with support of at least 0.8 are right 97% to 100% (E5). |
| Design | [DS10](DS/DS10-thinking.md) Thinking, [DS17](DS/DS17-why-it-works.md) Why it works, and how far, [DS24](../../archive/docs/specs/DS/DS24-decomposition.md) Decomposition |

## NFS-09 Fail fast: validate small, design for large

The idea must be invalidated quickly if it is wrong, on small controlled classes, before any work at scale.

| | |
| --- | --- |
| Requirements | [UR-10](UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible), [UR-14](UR.md#ur-14-validate-small-design-for-large) |
| Criterion | Each gate has a number that stops the work. |
| Measured | The naive version (answer only, forward search) is invalidated: on GSM8K the smallest trace is the reference computation for 38% of the easiest quarter (E2). Gates G1 to G4 are defined; G1 was run with one reader and falls 1.6 points short on GSM8K. |
| Design | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md) Feasibility |

## NFS-10 Runs on a DGX Spark; CPU first

The experiments run on a DGX Spark (20 Arm cores, 128 GB of unified memory); whatever can run on a CPU does.

| | |
| --- | --- |
| Requirements | [UR-08](UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark) |
| Criterion | No experiment needs more than the Spark. |
| Measured | Everything measured so far ran on two CPU cores; a GPU is needed only for the neural student M1. |
| Design | [DS08](../../archive/docs/specs/DS/DS08-plan.md) Plan |

## NFS-11 Robust to the nuances of natural language

The nuances of natural language are the main barrier to a formalisation; lookup must be tolerant, and ambiguity is reduced by explicit links.

| | |
| --- | --- |
| Requirements | [UR-13](UR.md#ur-13-tolerant-kb-lookup), [UR-41](UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals), [UR-27](UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching) |
| Criterion | Inflected and near forms are found; links between mentions are checked steps. |
| Measured | E3: inflected forms found 0% by exact match, 65.8% by normal form, 84.2% by near match. Reading: soplang-nlu (`spacy-direct`) gives a valid circuit for 2,000 of 2,000 micro-world texts and 7,471 of 7,473 GSM8K questions. Links between mentions: not measured (D2). |
| Design | [DS06](DS/DS06-kb.md) The knowledge base, [DS28](../../archive/docs/specs/DS/DS28-meaning.md) Meaning in memory |

## NFS-12 Documentation for programmers, in SOP Lang terms, with the why; in English; on the GAMP model

The audience is programmers, not ML researchers. Explanations use wire types, ids, typed keys and values, say why and on what basis, and use no metaphors. The documentation is organised as user requirements, functional and non-functional specifications, and design specifications, in the owner's way of speaking.

| | |
| --- | --- |
| Requirements | [UR-21](UR.md#ur-21-training-and-operation-explained-for-programmers), [UR-22](UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values), [UR-23](UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors), [UR-44](UR.md#ur-44-the-documentation-on-the-gamp-model), [UR-31](UR.md#ur-31-related-work-as-a-separate-page), [UR-47](UR.md#ur-47-everything-coherent) |
| Criterion | Every design specification traces to a requirement; every requirement is answered. |
| Measured | This folder; the tables in [README](README.md#traceability). |
| Design | [DS12](DS/DS12-training.md) How training works, [DS13](../../archive/docs/specs/DS/DS13-solving.md) How solving works, [DS14](DS/DS14-sop-and-the-model.md) SOP Lang and the model, [DS15](DS/DS15-model-in-sop-terms.md) The model in SOP terms, [DS16](DS/DS16-why-this-call.md) Why this call, [DS21](../../archive/docs/specs/DS/DS21-related-work.md) Related work |

## NFS-13 Measured, reproducible, committed

The answers go into the documentation; every number has a script and a result file; everything is on main.

| | |
| --- | --- |
| Requirements | [UR-54](UR.md#ur-54-the-answers-go-into-the-documentation-commit-and-push), [UR-40](UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main) |
| Criterion | Tests pass; links resolve; a rerun gives the same numbers. |
| Measured | 40 Python tests and 85 Node tests; reruns of E1, E4 and E5 give the same numbers. |
| Design | [DS08](../../archive/docs/specs/DS/DS08-plan.md) Plan |

## NFS-14 Reuse what exists; complement the LLMs

We do not want to beat the LLMs; we complement them. What exists in the project family (the SOP Lang library, goal-to-tool, the knowledge worlds) is reused, not rebuilt.

| | |
| --- | --- |
| Requirements | [UR-32](UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms), [UR-40](UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main) |
| Criterion | A capability that exists is wrapped as a TWire. |
| Measured | The importers and 60 reasoning tools of goal-to-tool are in this repository; the planner and the composer of the library are still to be wrapped. |
| Design | [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md) Narratives and documents, [DS26](../../archive/docs/specs/DS/DS26-blockers.md) What blocks an iteration, [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) Brought over from goal-to-tool |

## NFS-15 What is claimed about generalisation is argued and measured

Why it works and how far it generalises is argued from first principles and tested where it can fail.

| | |
| --- | --- |
| Requirements | [UR-24](UR.md#ur-24-why-it-works-and-how-far-it-generalises), [UR-25](UR.md#ur-25-general-understanding-system-2-rules-or-models-typed-wires-or-plain-text) |
| Criterion | Each claim names the experiment that could refute it. |
| Measured | Left-out families: 0% on three of five (E1); a wording never trained on: 0% and 11% (E6). |
| Design | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md) Feasibility, [DS17](DS/DS17-why-it-works.md) Why it works, and how far, [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md) Scale and kinds of thinking |

## NFS-16 No logic for solving a request in the core; very generic code

Everything that solves comes from the solving knowledge in the model and from tools; the code of the core is generic over wire types and over tools.

| | |
| --- | --- |
| Requirements | [UR-46](UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded), [UR-45](UR.md#ur-45-the-syntactic-analysis-comes-from-outside), [UR-48](UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-49](UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data) |
| Criterion | The core names no wire type of the reader and registers no tool; the encoder of the model takes its key names from the data. |
| Measured | Both hold and are enforced (`tests/test_architecture.py`): the model names no key and no wire type, and no check is registered. With no hand-written rule, the three architectures solve 96% to 100% of new problems of five trained kinds of task (E8). |
| Design | [DS30](DS/DS30-core-and-tools.md) Core and tools, [DS05](DS/DS05-model.md) The model, [DS31](DS/DS31-vsa-points.md) VSA points, [DS32](DS/DS32-three-architectures.md) Three architectures |
