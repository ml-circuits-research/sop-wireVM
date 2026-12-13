# sop-wireVM: specifications

What sop-wireVM is meant to be, what it must do and how well, the design chosen, what was measured, and what to
run next. The documents follow the GAMP model: requirements, then specifications, then design, each traced to
the one before.

| Document | Holds | Items |
| --- | --- | --- |
| [UR.md](UR.md) | **User requirements**: what the owner asked for, in the owner's words | UR-01 to UR-48 |
| [FS.md](FS.md) | **Functional specification**: what the system does, and whether each function is built, measured or proposed | FS-01 to FS-23 |
| [NFS.md](NFS.md) | **Non-functional specification**: scale, speed, cost of training data, traceability, documentation; each with a criterion and what was measured | NFS-01 to NFS-16 |
| [DS/](#design-specifications) | **Design specifications**: how each function is designed, with the evidence. Each opens with the request in the owner's words and the items it traces to | DS01 to DS30 |

Reference material that is not a specification: [docs/knowledge](../knowledge/README.md) (import rules and
procedures) and [experiments](../../experiments/README.md) (every measurement, with its command).

Written from 2026-12-12; everything marked *measured* was run and can be run again from `experiments/`. What
to decide first, and by which experiment: [the plan](DS/DS08-plan.md#decide-first-experiments-that-choose-between-alternatives).

## Namespaces of wire types

A wire's type is `namespace.name`. Names are written in full where this project chose them; two short ones come
from the knowledge worlds and are kept as they are there.

| Namespace | Holds | Defined by |
| --- | --- | --- |
| `core.` | the types of SOP Lang itself: `core.type`, `core.slot`, `core.rule` | SOP Lang |
| `syntax.` | the syntactic analysis of a text: `syntax.clause`, `syntax.nominal`, `syntax.relation`, `syntax.coordination` | soplang-nlu |
| `semantic-goal.`, `nlu.` | that library's goal layer and reader metadata (not used by the machine) | soplang-nlu |
| `std.` | functions of the SOP Lang library: `std.plan`, `std.compose` | soplang-words-lib |
| `k.` | **knowledge**: facts of one domain (`k.units.unit`, `k.procedures.method`, `k.genres`); 40 worlds | sop-knowledge-worlds |
| `w.` | **world schemas**: the vocabulary a domain is described in, mostly types without data (`w.lang.en`, `w.document`); 25 | sop-knowledge-worlds |
| `vm.` | the machine's own wires: `vm.num` (a number in memory), `vm.bound` (a limit in force) | this repository |
| `tool.` | the TWires: calls (`tool.mul`, `tool.halt`, `tool.kb-find`) and their contracts (`tool.param`, `tool.call`) | this repository |
| `meaning.` | meaning lifted from syntax, step by step: `meaning.fact`, `meaning.ask`, `meaning.same`, `meaning.link`, `meaning.prefer` (proposed, [DS28](DS/DS28-meaning.md)) | this repository |
| `event.`, `summary.`, `doc.`, `goal.` | order of events, summary points, document trees, goals and subgoals (proposed: [DS20](DS/DS20-narratives-and-documents.md), [DS24](DS/DS24-decomposition.md)) | this repository |
| `kb.` | mappings and statements of the KB: `kb.map`, `kb.statement` | this repository |
| `teach.` | a teaching spec: templates, sentences, twins ([DS29](DS/DS29-teaching-a-twire.md)) | this repository |
| `kin.` | the family-relation micro-world's facts | `worlds/kin/` |

Long names cost nothing that matters: the type is written once per wire and the keys stay short; a large store
keeps each type once, in its dictionary.

## The idea in short

A person states a problem in natural language. [soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu)
reads the text and writes how each sentence is built, as SOP Lang wires. sop-wireVM is a small virtual machine
that takes these wires and reaches an answer by executing **TWires**: instructions that are themselves SOP Lang
wires, with typed parameters (references to wires in working memory) and code that carries out their meaning.

```sop
@t1 tool.kb-find about=$w6        # "half as many clips": look the words up, the KB brings @k.half value=0.5
@t2 tool.mul a=$q1 b=$k.half      # 48 * 0.5  ->  @r1 vm.num value=24 by=$t2
@t3 tool.add a=$q1 b=$r1          # 48 + 24   ->  @r2 vm.num value=72 by=$t3
@t4 tool.halt answer=$r2
```

A model predicts the next TWire and its references; the machine executes it; this repeats until `tool.halt`.
The system teaches itself: from problems with solutions it discovers the TWire sequences that lead to the
solutions, then trains the model on them, so that it solves new problems of the same class.

## Verdict

| Question | Answer |
| --- | --- |
| Is the machine itself feasible? | Yes. It is built and tested here (`wirevm/`, 40 tests), and its wires load in the SOP Lang engine sopworld. |
| Does the self-learning loop work end to end? | Yes, on a micro-world whose texts are read by soplang-nlu: with worked steps and one twin problem, 99.5% and 99.8% of unseen problems of the trained families are solved (*measured*, E1, two seeds). |
| Is the naive version feasible (final answer only, forward search)? | No. On GSM8K the smallest trace that reaches the answer is the reference computation for 38% of the easiest quarter of problems, and for 7% of those with four operations (*measured*, E2). The rest are shortcuts. |
| What fixes it? | Using what a solution gives beyond the answer: its steps (the trace is then determined for 73% of GSM8K problems, up to constants) and a twin problem with other numbers (*measured*, E1 and E2). |
| Can a new TWire be taught cheaply? | Within trained wordings, yes: a tool module, a spec of about 50 lines of text templates, two minutes on one CPU core, no language model; 20 to 50 generated problems suffice (*measured*, two TWires). Not across wordings with the baseline model: a wording never trained on is mostly not solved (0% and 11%), and more examples do not help. |
| Does it solve combinations it has not seen? | Not by its first choice (0% on three of five left-out families). Five to twenty solved examples are enough (67% to 100% with five, 100% with twenty, on those three), and where an engine does the chaining no example is needed (*measured*, E1b, E4). |
| Can sophisticated engines be instructions? | Yes. The rule engine sopworld runs behind one TWire, reads the syntax wires with rules, and returns facts with proofs; questions that need rules never seen in training were solved 100% (*measured*, E4, a micro-world). |
| Can it think when the first choice fails? | Yes: variants, checks without an answer key, a vote, abstention. It adds 2 to 8 points for imperfect models, and what it answers with high support is right 97% to 100% of the time. Learning from its own unverified decisions does not work (*measured*, E5). |
| Is the text really read by soplang-nlu? | Yes, since 2026-12-13: every circuit comes from the library (its `spacy-direct` strategy); nothing here writes syntax wires. On GSM8K, 7,471 of 7,473 questions get a valid circuit and 93.4% of problems have every digit operand lifted (*measured*, G1). The library's trained readers were not run. |
| What is not shown yet? | The trained readers of soplang-nlu (their models are not in its repository), real wording beyond templates, a neural model, retrieval from a large KB, more than one sentence shape for the engine, and a strong check for arithmetic. |
| Will it scale to billions of KB wires? | Storage and lookup: yes, with known engines. The open risk is choosing the right wire among many, not finding wires fast. |

The path proposed: validate the gates G1 to G3 first ([DS07](DS/DS07-feasibility.md#fail-fast-gates)), on
controlled problem classes, and G4 on a small clean KB, before any work at scale.

## Design specifications

New to the project and a programmer? Read [DS16](DS/DS16-why-this-call.md), [DS15](DS/DS15-model-in-sop-terms.md),
[DS12](DS/DS12-training.md) and [DS13](DS/DS13-solving.md) first.

| DS | What it answers | Requirements | State |
| --- | --- | --- | --- |
| [DS01](DS/DS01-machine.md) The machine | The three memories, the loop, provenance, what the run time does by itself | [UR-03](UR.md#ur-03-three-memories-kb-ctxt-wmem), [UR-11](UR.md#ur-11-wmem-append-only-with-provenance) | Built and tested. |
| [DS02](DS/DS02-twires.md) TWires | The contract of a TWire, the minimal set for validation, how to add one | [UR-04](UR.md#ur-04-instructions-are-twires), [UR-06](UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible) | Built: seven TWires in the minimal set and five more tool modules. |
| [DS03](DS/DS03-adapter.md) The adapter | What soplang-nlu really returns and how it becomes working memory | [UR-02](UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu), [UR-45](UR.md#ur-45-the-syntactic-analysis-comes-from-outside) | The adapter and the reading client are built; circuits come from the `spacy-direct` strategy of soplang-nlu; its trained readers were not run here. |
| [DS04](DS/DS04-self-learning.md) Self-learning | Trace discovery without blind search, anti-shortcut checks, the training loop | [UR-07](UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-12](UR.md#ur-12-no-blind-search) | Built and measured (E1, E2). |
| [DS05](DS/DS05-model.md) The model | The next-TWire model: its interface, the baseline, what to train on the DGX Spark | [UR-05](UR.md#ur-05-a-model-predicts-the-next-twire), [UR-16](UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm) | The baseline M0 is built and measured; the neural student M1 is proposed. |
| [DS06](DS/DS06-kb.md) The knowledge base | Tolerant lookup, scaling from thousands to billions of wires, sources | [UR-09](UR.md#ur-09-a-kb-of-millions-or-billions-of-wires), [UR-13](UR.md#ur-13-tolerant-kb-lookup) | The interface and tolerant lookup are built and measured (E3); large stores are not connected. |
| [DS07](DS/DS07-feasibility.md) Feasibility | Evidence, risks, the fail-fast gates, what would invalidate the idea | [UR-10](UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible), [UR-14](UR.md#ur-14-validate-small-design-for-large), [UR-15](UR.md#ur-15-discovering-combinations-hundreds-of-tools) | Analysis from measurements; gates G1 to G4 defined; G1 run with one reader of soplang-nlu. |
| [DS08](DS/DS08-plan.md) Plan | Data, the order of experiments on the DGX Spark, the layout of this repository | [UR-08](UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark), [UR-42](UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices) | The plan; it changes as experiments decide. |
| [DS09](DS/DS09-engines.md) Engines | A rule engine, a solver or a query engine as one instruction; composition inside the engine | [UR-18](UR.md#ur-18-instructions-that-call-an-engine-prolog-z3) | Built and measured for one rule engine (E4). |
| [DS10](DS/DS10-thinking.md) Thinking | Trying variants, checking them, deciding or abstaining, consolidating what held | [UR-19](UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) | Built and measured (E5). |
| [DS11](DS/DS11-context.md) Context | Statements, constraints and preferences of a session; how they act; context against the KB | [UR-20](UR.md#ur-20-context-rules-information-preferences) | Built for statements in force and bounds; lifting a turn by meaning steps proposed. |
| [DS12](DS/DS12-training.md) How training works | For programmers: inputs, discovery, training examples, features, the learning rule, the model file | [UR-21](UR.md#ur-21-training-and-operation-explained-for-programmers) | Explains what is built. |
| [DS13](DS/DS13-solving.md) How solving works | For programmers: inputs, how the model is asked at every step, who decides what, outputs | [UR-21](UR.md#ur-21-training-and-operation-explained-for-programmers) | Explains what is built. |
| [DS14](DS/DS14-sop-and-the-model.md) SOP Lang and the model | What is SOP Lang in the system and what is not | [UR-21](UR.md#ur-21-training-and-operation-explained-for-programmers) | Explains what is built. |
| [DS15](DS/DS15-model-in-sop-terms.md) The model in SOP terms | Step by step: from types, keys, values and references to integers, to a score, back to a call with wire ids; the model's size | [UR-22](UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values) | Explains what is built. |
| [DS16](DS/DS16-why-this-call.md) Why this call | The components that choose a call, and the exact basis of one decision, fact by fact | [UR-23](UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors), [UR-17](UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm) | Explains what is built; `Policy.explain` shows the basis of a call. |
| [DS17](DS/DS17-why-it-works.md) Why it works, and how far | First-principles argument, a rule for generalisation, errors along chains; formalisation against text; general understanding; System 2; rules or models | [UR-24](UR.md#ur-24-why-it-works-and-how-far-it-generalises) | Argument, with the measurements that support or limit it. |
| [DS18](DS/DS18-scale-and-kinds-of-thinking.md) Scale and kinds of thinking | Tools against GPT-2/3; tools for kinds of reasoning; cost of a step against tools and wires (measured); engines that reason step by step | [UR-25](UR.md#ur-25-general-understanding-system-2-rules-or-models-typed-wires-or-plain-text), [UR-26](UR.md#ur-26-how-many-tools-and-how-fast) | Analysis; the cost of a step is measured (E1e). |
| [DS19](DS/DS19-memory-in-practice.md) Memory in practice | How WMem is filled from context and KB; irrelevant wires; going back (forks, layers); searches as tools; order in time; ingesting a document | [UR-27](UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching), [UR-29](UR.md#ur-29-ingesting-a-large-document-a-book) | Partly built (`tool.drop`, `tool.save`, forks; E1f); the rest proposed. |
| [DS20](DS/DS20-narratives-and-documents.md) Narratives and documents | Proposed: events and their order, symbolic summaries, composition from content and instructions, text output, document wires | [UR-28](UR.md#ur-28-sequences-of-facts-in-time), [UR-30](UR.md#ur-30-summaries-stories-text-out-of-wmem-the-structure-of-documents), [UR-32](UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms) | Proposed; the contracts are accepted by the SOP Lang engine. |
| [DS21](DS/DS21-related-work.md) Related work | RAPTOR, GraphRAG, MemGPT, QuALITY, NarrativeQA, BookSum, MATRES, Logic-LM, Re3, SimpleNLG and more: what they did and what to take | [UR-31](UR.md#ur-31-related-work-as-a-separate-page) | Reference. |
| [DS22](DS/DS22-training-across-tasks.md) Training across tasks | One recipe for any task whose solutions give steps; how each kind fits; combinations of tasks; where language models may help and how they are kept honest | [UR-33](UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination) | The recipe is specified and practised on the micro-world and GSM8K. |
| [DS23](DS/DS23-step-datasets.md) Step-by-step datasets | Datasets with programs, proofs, decompositions, supporting facts or step labels, and how each maps to TWires | [UR-34](UR.md#ur-34-datasets-of-step-by-step-thinking) | Reference; one converter (GSM8K) and one audit (FinQA) exist. |
| [DS24](DS/DS24-decomposition.md) Decomposition | Long tasks: split, solve each part in its own machine, check locally, compose; why checks, not splitting, give reliability; general skill or domain knowledge | [UR-35](UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning), [UR-36](UR.md#ur-36-tools-that-isolate-subproblems-and-the-initial-wmem-of-each) | Proposed; the contracts are accepted by the SOP Lang engine; the arithmetic is simulated. |
| [DS25](DS/DS25-knowledge.md) Knowledge | What the project family already has (46 knowledge worlds, YAGO imported in full); a measured import; complex facts as wires; semantic-web standards; importers as mappings | [UR-37](UR.md#ur-37-the-kb-analysed-in-depth), [UR-38](UR.md#ur-38-import-tools-that-are-natural-and-simple-to-use) | Analysis; one importer by mappings is built and measured. |
| [DS26](DS/DS26-blockers.md) What blocks an iteration | The blockers, most blocking first, and what removes each; a correction: reuse the library's planner and composer | [UR-39](UR.md#ur-39-what-would-prevent-an-iteration-of-implementation) | Analysis. |
| [DS27](DS/DS27-from-goal-to-tool.md) Brought over from goal-to-tool | The RDF importer, the Wikidata property vocabulary, the knowledge-world catalog, 60 reasoning tools, a FinQA audit: what came over, how it maps to TWires, what stayed behind, what goal-to-tool's results teach | [UR-40](UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main) | Tools brought over and tested; not yet wired into the machine. |
| [DS28](DS/DS28-meaning.md) Meaning in memory | Tying pronouns and connectives, lifting syntax wires to statements, goals and preferences, step by step: what syntax keeps and lacks, the proposed wires and TWires, what semantic-goal contributes, labels, how to judge it | [UR-41](UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals) | Proposed; the contracts are accepted by the SOP Lang engine. |
| [DS29](DS/DS29-teaching-a-twire.md) Teaching a TWire | The skill `teach-twire` and `wirevm/teach/`: from a tool module and a small spec of templates to verified traces, data gates, a fine-tuned model and benchmark examples, on CPU with no language model; measured on two new TWires; the limits | [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools) | Built and measured (E6). |
| [DS30](DS/DS30-core-and-tools.md) Core and tools | The two rules that bound the code: syntax comes from soplang-nlu, all processing is in tools; what lives where; how they are enforced; what still departs | [UR-45](UR.md#ur-45-the-syntactic-analysis-comes-from-outside), [UR-46](UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) | Built; enforced by `tests/test_architecture.py`; one documented departure, the encoder of the baseline model. |

## Traceability

Every user requirement, the functions and qualities that specify it, and the design specifications that answer it.

| Requirement | Functions | Qualities | Design |
| --- | --- | --- | --- |
| [UR-01](UR.md#ur-01-a-self-learning-problem-solving-system) A self-learning problem-solving system | [FS-01](FS.md#fs-01-a-virtual-machine-with-three-memories) | — | [DS01](DS/DS01-machine.md) |
| [UR-02](UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu) Natural language formalised by the syntactic analysis of soplang-nlu | [FS-05](FS.md#fs-05-reading-natural-language-into-wires) | — | [DS03](DS/DS03-adapter.md), [DS30](DS/DS30-core-and-tools.md) |
| [UR-03](UR.md#ur-03-three-memories-kb-ctxt-wmem) Three memories: KB, CTXT, WMem | [FS-01](FS.md#fs-01-a-virtual-machine-with-three-memories) | — | [DS01](DS/DS01-machine.md) |
| [UR-04](UR.md#ur-04-instructions-are-twires) Instructions are TWires | [FS-02](FS.md#fs-02-twires-instructions-that-are-sop-lang-wires) | — | [DS02](DS/DS02-twires.md), [DS14](DS/DS14-sop-and-the-model.md) |
| [UR-05](UR.md#ur-05-a-model-predicts-the-next-twire) A model predicts the next TWire | [FS-04](FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire) | — | [DS01](DS/DS01-machine.md), [DS05](DS/DS05-model.md), [DS13](DS/DS13-solving.md), [DS16](DS/DS16-why-this-call.md) |
| [UR-06](UR.md#ur-06-a-minimal-set-of-twires-and-the-set-is-extensible) A minimal set of TWires, and the set is extensible | [FS-03](FS.md#fs-03-a-minimal-twire-set-that-can-be-extended) | [NFS-06](NFS.md#nfs-06-the-twire-set-is-extensible) | [DS02](DS/DS02-twires.md), [DS09](DS/DS09-engines.md), [DS30](DS/DS30-core-and-tools.md) |
| [UR-07](UR.md#ur-07-self-learning-from-problems-and-solutions) Self-learning from problems and solutions | [FS-06](FS.md#fs-06-finding-the-twire-steps-of-a-solved-problem), [FS-07](FS.md#fs-07-training-the-model-on-verified-steps) | — | [DS04](DS/DS04-self-learning.md), [DS05](DS/DS05-model.md), [DS12](DS/DS12-training.md), [DS15](DS/DS15-model-in-sop-terms.md) |
| [UR-08](UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark) Feasibility, simulations, an experiment for the DGX Spark | [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | [NFS-10](NFS.md#nfs-10-runs-on-a-dgx-spark-cpu-first) | [DS07](DS/DS07-feasibility.md), [DS08](DS/DS08-plan.md), [DS26](DS/DS26-blockers.md) |
| [UR-09](UR.md#ur-09-a-kb-of-millions-or-billions-of-wires) A KB of millions or billions of wires | [FS-08](FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant) | [NFS-01](NFS.md#nfs-01-the-kb-scales-to-millions-or-billions-of-wires) | [DS06](DS/DS06-kb.md), [DS19](DS/DS19-memory-in-practice.md), [DS25](DS/DS25-knowledge.md) |
| [UR-10](UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible) Invalidate the idea quickly, propose something feasible | [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | [NFS-09](NFS.md#nfs-09-fail-fast-validate-small-design-for-large) | [DS07](DS/DS07-feasibility.md), [DS08](DS/DS08-plan.md), [DS26](DS/DS26-blockers.md) |
| [UR-11](UR.md#ur-11-wmem-append-only-with-provenance) WMem append-only, with provenance | [FS-01](FS.md#fs-01-a-virtual-machine-with-three-memories) | [NFS-07](NFS.md#nfs-07-everything-in-memory-can-be-traced-to-where-it-came-from) | [DS01](DS/DS01-machine.md) |
| [UR-12](UR.md#ur-12-no-blind-search) No blind search | [FS-06](FS.md#fs-06-finding-the-twire-steps-of-a-solved-problem) | — | [DS04](DS/DS04-self-learning.md) |
| [UR-13](UR.md#ur-13-tolerant-kb-lookup) Tolerant KB lookup | [FS-08](FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant) | [NFS-11](NFS.md#nfs-11-robust-to-the-nuances-of-natural-language) | [DS06](DS/DS06-kb.md), [DS19](DS/DS19-memory-in-practice.md), [DS28](DS/DS28-meaning.md) |
| [UR-14](UR.md#ur-14-validate-small-design-for-large) Validate small, design for large | [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | [NFS-09](NFS.md#nfs-09-fail-fast-validate-small-design-for-large) | [DS07](DS/DS07-feasibility.md), [DS08](DS/DS08-plan.md), [DS26](DS/DS26-blockers.md) |
| [UR-15](UR.md#ur-15-discovering-combinations-hundreds-of-tools) Discovering combinations; hundreds of tools | [FS-10](FS.md#fs-10-instructions-that-call-an-engine), [FS-20](FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination) | [NFS-05](NFS.md#nfs-05-hundreds-of-examples-for-a-new-tool-not-tens-of-thousands) | [DS07](DS/DS07-feasibility.md), [DS09](DS/DS09-engines.md), [DS18](DS/DS18-scale-and-kinds-of-thinking.md), [DS22](DS/DS22-training-across-tasks.md), [DS23](DS/DS23-step-datasets.md), [DS27](DS/DS27-from-goal-to-tool.md), [DS29](DS/DS29-teaching-a-twire.md) |
| [UR-16](UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm) A small, fast, efficient model; not necessarily an LLM | [FS-07](FS.md#fs-07-training-the-model-on-verified-steps) | [NFS-03](NFS.md#nfs-03-a-small-fast-efficient-model-no-llm-at-run-time) | [DS05](DS/DS05-model.md), [DS12](DS/DS12-training.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md) |
| [UR-17](UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm) Choosing the parameters of a call without an LLM | [FS-04](FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire) | [NFS-03](NFS.md#nfs-03-a-small-fast-efficient-model-no-llm-at-run-time) | [DS01](DS/DS01-machine.md), [DS05](DS/DS05-model.md), [DS13](DS/DS13-solving.md), [DS16](DS/DS16-why-this-call.md) |
| [UR-18](UR.md#ur-18-instructions-that-call-an-engine-prolog-z3) Instructions that call an engine: Prolog, Z3 | [FS-10](FS.md#fs-10-instructions-that-call-an-engine) | [NFS-06](NFS.md#nfs-06-the-twire-set-is-extensible) | [DS02](DS/DS02-twires.md), [DS09](DS/DS09-engines.md), [DS18](DS/DS18-scale-and-kinds-of-thinking.md), [DS27](DS/DS27-from-goal-to-tool.md) |
| [UR-19](UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) Thinking: looking for variants, verifying, consolidating | [FS-11](FS.md#fs-11-thinking-when-the-first-try-is-not-enough) | [NFS-08](NFS.md#nfs-08-reliability-does-not-drop-on-long-problems) | [DS10](DS/DS10-thinking.md), [DS17](DS/DS17-why-it-works.md), [DS24](DS/DS24-decomposition.md), [DS30](DS/DS30-core-and-tools.md) |
| [UR-20](UR.md#ur-20-context-rules-information-preferences) Context: rules, information, preferences | [FS-12](FS.md#fs-12-context-what-was-said-and-what-is-in-force) | — | [DS11](DS/DS11-context.md) |
| [UR-21](UR.md#ur-21-training-and-operation-explained-for-programmers) Training and operation explained for programmers | [FS-21](FS.md#fs-21-saying-why-a-call-was-chosen) | [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](DS/DS21-related-work.md) |
| [UR-22](UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values) In SOP Lang terms: wire types, wire ids, typed keys, values | [FS-21](FS.md#fs-21-saying-why-a-call-was-chosen) | [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](DS/DS21-related-work.md) |
| [UR-23](UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors) The why and the basis of a decision, without metaphors | [FS-21](FS.md#fs-21-saying-why-a-call-was-chosen) | [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](DS/DS21-related-work.md) |
| [UR-24](UR.md#ur-24-why-it-works-and-how-far-it-generalises) Why it works, and how far it generalises | — | [NFS-15](NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured) | [DS07](DS/DS07-feasibility.md), [DS17](DS/DS17-why-it-works.md), [DS18](DS/DS18-scale-and-kinds-of-thinking.md) |
| [UR-25](UR.md#ur-25-general-understanding-system-2-rules-or-models-typed-wires-or-plain-text) General understanding, System 2, rules or models, typed wires or plain text | — | [NFS-15](NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured) | [DS07](DS/DS07-feasibility.md), [DS17](DS/DS17-why-it-works.md), [DS18](DS/DS18-scale-and-kinds-of-thinking.md) |
| [UR-26](UR.md#ur-26-how-many-tools-and-how-fast) How many tools, and how fast | — | [NFS-02](NFS.md#nfs-02-a-step-stays-fast-with-more-tools-and-more-working-memory) | [DS18](DS/DS18-scale-and-kinds-of-thinking.md), [DS19](DS/DS19-memory-in-practice.md) |
| [UR-27](UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching) Working memory in practice: filling, removing, going back, searching | [FS-08](FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant), [FS-13](FS.md#fs-13-working-memory-in-practice) | [NFS-02](NFS.md#nfs-02-a-step-stays-fast-with-more-tools-and-more-working-memory), [NFS-11](NFS.md#nfs-11-robust-to-the-nuances-of-natural-language) | [DS06](DS/DS06-kb.md), [DS18](DS/DS18-scale-and-kinds-of-thinking.md), [DS19](DS/DS19-memory-in-practice.md), [DS28](DS/DS28-meaning.md) |
| [UR-28](UR.md#ur-28-sequences-of-facts-in-time) Sequences of facts in time | [FS-14](FS.md#fs-14-the-order-of-facts-in-time) | — | [DS20](DS/DS20-narratives-and-documents.md) |
| [UR-29](UR.md#ur-29-ingesting-a-large-document-a-book) Ingesting a large document, a book | [FS-15](FS.md#fs-15-ingesting-a-large-document-or-a-book) | — | [DS19](DS/DS19-memory-in-practice.md), [DS20](DS/DS20-narratives-and-documents.md), [DS21](DS/DS21-related-work.md) |
| [UR-30](UR.md#ur-30-summaries-stories-text-out-of-wmem-the-structure-of-documents) Summaries, stories, text out of WMem, the structure of documents | [FS-16](FS.md#fs-16-summaries-stories-text-out-of-memory-the-structure-of-documents) | — | [DS20](DS/DS20-narratives-and-documents.md) |
| [UR-31](UR.md#ur-31-related-work-as-a-separate-page) Related work, as a separate page | — | [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](DS/DS21-related-work.md) |
| [UR-32](UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms) Writing a book or an article; we complement the LLMs | [FS-16](FS.md#fs-16-summaries-stories-text-out-of-memory-the-structure-of-documents) | [NFS-14](NFS.md#nfs-14-reuse-what-exists-complement-the-llms) | [DS20](DS/DS20-narratives-and-documents.md), [DS26](DS/DS26-blockers.md), [DS27](DS/DS27-from-goal-to-tool.md) |
| [UR-33](UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination) Training on as many types of tasks as possible, and on their combination | [FS-20](FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination) | [NFS-04](NFS.md#nfs-04-training-data-of-quality-cheap-and-fast-on-cpu) | [DS04](DS/DS04-self-learning.md), [DS22](DS/DS22-training-across-tasks.md), [DS23](DS/DS23-step-datasets.md), [DS29](DS/DS29-teaching-a-twire.md) |
| [UR-34](UR.md#ur-34-datasets-of-step-by-step-thinking) Datasets of step-by-step thinking | [FS-20](FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination) | — | [DS22](DS/DS22-training-across-tasks.md), [DS23](DS/DS23-step-datasets.md) |
| [UR-35](UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning) Hierarchical decomposition into subproblems, from the beginning | [FS-17](FS.md#fs-17-hierarchical-decomposition-into-subproblems) | [NFS-08](NFS.md#nfs-08-reliability-does-not-drop-on-long-problems) | [DS10](DS/DS10-thinking.md), [DS17](DS/DS17-why-it-works.md), [DS24](DS/DS24-decomposition.md) |
| [UR-36](UR.md#ur-36-tools-that-isolate-subproblems-and-the-initial-wmem-of-each) Tools that isolate subproblems, and the initial WMem of each | [FS-17](FS.md#fs-17-hierarchical-decomposition-into-subproblems) | — | [DS24](DS/DS24-decomposition.md) |
| [UR-37](UR.md#ur-37-the-kb-analysed-in-depth) The KB, analysed in depth | [FS-09](FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms) | [NFS-01](NFS.md#nfs-01-the-kb-scales-to-millions-or-billions-of-wires) | [DS06](DS/DS06-kb.md), [DS25](DS/DS25-knowledge.md), [DS27](DS/DS27-from-goal-to-tool.md) |
| [UR-38](UR.md#ur-38-import-tools-that-are-natural-and-simple-to-use) Import tools that are natural and simple to use | [FS-09](FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms) | — | [DS25](DS/DS25-knowledge.md), [DS27](DS/DS27-from-goal-to-tool.md) |
| [UR-39](UR.md#ur-39-what-would-prevent-an-iteration-of-implementation) What would prevent an iteration of implementation | [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | — | [DS07](DS/DS07-feasibility.md), [DS08](DS/DS08-plan.md), [DS26](DS/DS26-blockers.md) |
| [UR-40](UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main) Take what is useful from goal-to-tool; everything in main | [FS-09](FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms) | [NFS-13](NFS.md#nfs-13-measured-reproducible-committed), [NFS-14](NFS.md#nfs-14-reuse-what-exists-complement-the-llms) | [DS08](DS/DS08-plan.md), [DS20](DS/DS20-narratives-and-documents.md), [DS25](DS/DS25-knowledge.md), [DS26](DS/DS26-blockers.md), [DS27](DS/DS27-from-goal-to-tool.md) |
| [UR-41](UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals) More semantics in memory: pronouns, linking words, goals | [FS-18](FS.md#fs-18-more-semantics-in-memory-step-by-step) | [NFS-11](NFS.md#nfs-11-robust-to-the-nuances-of-natural-language) | [DS06](DS/DS06-kb.md), [DS28](DS/DS28-meaning.md) |
| [UR-42](UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices) The experiments to do at the beginning, where there are several choices | [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | — | [DS07](DS/DS07-feasibility.md), [DS08](DS/DS08-plan.md), [DS26](DS/DS26-blockers.md) |
| [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools) Quality training data, cheap and fast, on CPU; a skill for teaching tools | [FS-19](FS.md#fs-19-teaching-the-system-to-use-a-new-tool) | [NFS-04](NFS.md#nfs-04-training-data-of-quality-cheap-and-fast-on-cpu), [NFS-05](NFS.md#nfs-05-hundreds-of-examples-for-a-new-tool-not-tens-of-thousands) | [DS04](DS/DS04-self-learning.md), [DS07](DS/DS07-feasibility.md), [DS22](DS/DS22-training-across-tasks.md), [DS29](DS/DS29-teaching-a-twire.md) |
| [UR-44](UR.md#ur-44-the-documentation-on-the-gamp-model) The documentation on the GAMP model | — | [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](DS/DS21-related-work.md) |
| [UR-45](UR.md#ur-45-the-syntactic-analysis-comes-from-outside) The syntactic analysis comes from outside | [FS-05](FS.md#fs-05-reading-natural-language-into-wires) | [NFS-16](NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code) | [DS03](DS/DS03-adapter.md), [DS05](DS/DS05-model.md), [DS30](DS/DS30-core-and-tools.md) |
| [UR-46](UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) All the processing code stays in tools; nothing hardcoded | [FS-23](FS.md#fs-23-the-core-and-the-tools) | [NFS-16](NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code) | [DS02](DS/DS02-twires.md), [DS05](DS/DS05-model.md), [DS30](DS/DS30-core-and-tools.md) |
| [UR-47](UR.md#ur-47-everything-coherent) Everything coherent | — | [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](DS/DS21-related-work.md) |
| [UR-48](UR.md#ur-48-the-answers-go-into-the-documentation-commit-and-push) The answers go into the documentation; commit and push | — | [NFS-13](NFS.md#nfs-13-measured-reproducible-committed) | [DS08](DS/DS08-plan.md) |

## Open against the requirements

From the review that produced this structure (2026-12-13): requirements whose answer is designed but not built, or
built but not yet measured where it matters.

| Requirement | What is missing |
| --- | --- |
| [UR-02](UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu) | Circuits now come from soplang-nlu's `spacy-direct` strategy; its trained readers were not run here; on GSM8K 6.6% of problems lose a digit operand between the circuit and the machine (gate G1) |
| [UR-09](UR.md#ur-09-a-kb-of-millions-or-billions-of-wires), [UR-37](UR.md#ur-37-the-kb-analysed-in-depth) | The KB of the machine is not connected to the large stores; recall on a large KB is not measured (gate G4) |
| [UR-16](UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm), [UR-46](UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) | Only the baseline M0 exists. Its encoder names keys of the syntax schema (the one departure from the rule of generic code, DS30), and it gives a word it has not seen no weight, which is the measured limit of teaching a tool (DS29) |
| [UR-28](UR.md#ur-28-sequences-of-facts-in-time), [UR-29](UR.md#ur-29-ingesting-a-large-document-a-book), [UR-30](UR.md#ur-30-summaries-stories-text-out-of-wmem-the-structure-of-documents), [UR-32](UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms) | Proposed only (DS20); to be built over the composer of the SOP Lang library |
| [UR-35](UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning), [UR-36](UR.md#ur-36-tools-that-isolate-subproblems-and-the-initial-wmem-of-each) | Proposed only (DS24); experiments D3 and D4 |
| [UR-41](UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals) | Proposed only (DS28); experiment D2 |
| [UR-43](UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools) | Built for TWires with two number parameters; wordings never trained on are not solved (DS29) |

## What was run

| Experiment | Question | Result |
| --- | --- | --- |
| [E1](../../experiments/README.md#e1-the-self-learning-loop-on-a-micro-world) | Does discover-then-train work, and which kind of solution does it need? | Answer only: 60% of traces right, 71% solved. Steps and a twin: 99% right, 99.5% solved (seed 1). |
| [E2](../../experiments/README.md#e2-traces-on-gsm8k) | Can traces be recovered from real problems (GSM8K, 7,473)? | Answer only: mostly shortcuts. Steps: determined for 73%. 65% of solutions use a number the question does not show in digits. |
| [E1b](../../experiments/README.md#e1b-how-many-examples-a-new-combination-needs) | How many solved examples does a new combination of steps need? | None: 0%. Five: 67% to 100%. Twenty: 100%. |
| [E4](../../experiments/README.md#e4-a-rule-engine-behind-one-twire) | Can an engine be one instruction, learned in the loop? | Trained on grandparent questions only: sibling and uncle questions, never seen, 100%; arithmetic 99.6%. |
| [E5](../../experiments/README.md#e5-thinking) | Do variants, checks and a vote help? Can it learn from them without answers? | 2 to 8 points over the first choice; answers with support of 0.8 or more are right 97% to 100%; self-training without a real check fails. |
| [E3](../../experiments/README.md#e3-kb-lookup) | Does a bounded lookup stay fast as the KB grows? Which words does a tolerant lookup find? | 32 microseconds at 100 thousand and at 5 million wires. Inflected forms: 0% exact, 84% with the two string stages. |
| [E2 with an imported KB](../../experiments/README.md#e2-traces-on-gsm8k) | How many GSM8K problems have all their constants once the knowledge worlds are imported, with nothing written by hand? | 61.7% (35.0% with no constants, 72.3% with a hand lexicon, 73.6% with both). |
| [Teaching a TWire](DS/DS29-teaching-a-twire.md#what-was-measured) | How many generated problems does a new TWire need, and does the old model keep what it knew? | 20 to 50 problems with contrast problems: 92% to 100% on other numbers and other words, for two new TWires; old families kept with replay (99.5%), down to 88.8% without. A wording never trained on: 0% and 11% after fine-tuning, and more examples do not help. |
| [G1](../../experiments/README.md#g1-with-a-reader-of-soplang-nlu) | Do circuits read by soplang-nlu give the machine the numbers the solutions need (GSM8K, 7,473 questions)? | 7,471 valid circuits; 95.3% of digit operands lifted; every operand in 93.4% of problems. |
| Checks | Are the circuits and contracts real SOP Lang? | Every circuit is a reading by soplang-nlu, accepted by its `validateSyntax`; `schemas/wirevm.sop` and a run load in sopworld; TWires run as sopworld actions; the three proposed vocabularies load together. |
