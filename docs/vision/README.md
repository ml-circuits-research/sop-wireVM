# sop-wireVM: vision

This folder: what sop-wireVM is meant to be, the design chosen, what was measured before writing it down, and
what to run next. Written from 2026-12-12 from the owner's brief; everything marked *measured* was run then and can be run
again from `experiments/`. What to decide first, and by which experiment: [the plan](08-plan.md#decide-first-experiments-that-choose-between-alternatives).

## The idea in short

A person states a problem in natural language. [soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu)
reads the text and writes how each sentence is built, as SOP Lang wires. sop-wireVM is a small virtual machine
that takes these wires and reaches an answer by executing **TWires**: instructions that are themselves SOP Lang
wires, with typed parameters (references to wires in working memory) and code that carries out their meaning.

```sop
@t1 tw.kb-find about=$w6        # "half as many clips": look the words up, the KB brings @k.half value=0.5
@t2 tw.mul a=$q1 b=$k.half      # 48 * 0.5  ->  @r1 vm.num value=24 by=$t2
@t3 tw.add a=$q1 b=$r1          # 48 + 24   ->  @r2 vm.num value=72 by=$t3
@t4 tw.halt answer=$r2
```

A model predicts the next TWire and its references; the machine executes it; this repeats until `tw.halt`.
The system teaches itself: from problems with solutions it discovers the TWire sequences that lead to the
solutions, then trains the model on them, so that it solves new problems of the same class.

## Verdict

| Question | Answer |
| --- | --- |
| Is the machine itself feasible? | Yes. It is built and tested here (`wirevm/`, 35 tests), and its wires load in the SOP Lang engine sopworld. |
| Does the self-learning loop work end to end? | Yes, on a micro-world: with worked steps and one twin problem, 99.8% of unseen problems of the trained families are solved (*measured*, E1). |
| Is the naive version feasible (final answer only, forward search)? | No. On GSM8K the smallest trace that reaches the answer is the reference computation for 38% of the easiest quarter of problems, and for 7% of those with four operations (*measured*, E2). The rest are shortcuts. |
| What fixes it? | Using what a solution gives beyond the answer: its steps (the trace is then determined for 73% of GSM8K problems, up to constants) and a twin problem with other numbers (*measured*, E1 and E2). |
| Can a new TWire be taught cheaply? | Within trained wordings, yes: a plugin, a spec of about 60 lines, two minutes on one CPU core, no language model; 20 to 50 generated problems suffice (*measured*, two TWires). Not across wordings with the baseline model: what counts is how many wordings the templates cover. |
| Does it solve combinations it has not seen? | Not by its first choice (0% on three of five left-out families). Five to twenty solved examples are enough (71% to 100% with five, 100% with twenty), and where an engine does the chaining no example is needed (*measured*, E1b, E4). |
| Can sophisticated engines be instructions? | Yes. The rule engine sopworld runs behind one TWire, reads the syntax wires with rules, and returns facts with proofs; questions that need rules never seen in training were solved 100% (*measured*, E4, a micro-world). |
| Can it think when the first choice fails? | Yes: variants, checks without an answer key, a vote, abstention. It adds 2 to 7 points for imperfect models, and what it answers with high support is right 97% to 100% of the time. Learning from its own unverified decisions is not reliable (*measured*, E5). |
| What is not shown yet? | The real reader's circuits on real problems (its models are not in its repository), a neural model, retrieval from a large KB, more than one sentence shape for the engine, and a strong check for arithmetic. |
| Will it scale to billions of KB wires? | Storage and lookup: yes, with known engines. The open risk is choosing the right wire among many, not finding wires fast. |

The path proposed: validate three small gates in the first days ([07](07-feasibility.md#fail-fast-gates)), on
controlled problem classes and a small clean KB, before any work at scale.

## Pages

New to the project and a programmer? Read [16](16-why-this-call.md), [15](15-model-in-sop-terms.md), [12](12-training.md) and [13](13-solving.md) first, then [01](01-machine.md).

| Page | What it answers |
| --- | --- |
| [01 The machine](01-machine.md) | The three memories, the loop, provenance, what the run time does by itself |
| [02 TWires](02-twires.md) | The contract of a TWire, the minimal set for validation, how to add one |
| [03 The adapter](03-adapter.md) | What soplang-nlu really returns and how it becomes working memory |
| [04 Self-learning](04-self-learning.md) | Trace discovery without blind search, anti-shortcut checks, the training loop |
| [05 The model](05-model.md) | The next-TWire model: its interface, the baseline, what to train on the DGX Spark |
| [06 The knowledge base](06-kb.md) | Tolerant lookup, scaling from thousands to billions of wires, sources |
| [07 Feasibility](07-feasibility.md) | Evidence, risks, the fail-fast gates, what would invalidate the idea |
| [08 Plan](08-plan.md) | Data, the order of experiments on the DGX Spark, the layout of this repository |
| [09 Engines](09-engines.md) | A rule engine, a solver or a query engine as one instruction; composition inside the engine |
| [10 Thinking](10-thinking.md) | Trying variants, checking them, deciding or abstaining, consolidating what held |
| [11 Context](11-context.md) | Statements, constraints and preferences of a session; how they act; context against the KB |
| [12 How training works](12-training.md) | For programmers: inputs, discovery, training examples, features, the learning rule, the model file |
| [13 How solving works](13-solving.md) | For programmers: inputs, how the model is asked at every step, who decides what, outputs |
| [14 SOP Lang and the model](14-sop-and-the-model.md) | What is SOP Lang in the system and what is not |
| [15 The model in SOP terms](15-model-in-sop-terms.md) | Step by step: from types, keys, values and references to integers, to a score, back to a call with wire ids; the model's size |
| [16 Why this call](16-why-this-call.md) | The components that choose a call, and the exact basis of one decision, fact by fact |
| [17 Why it works, and how far](17-why-it-works.md) | First-principles argument, a rule for generalisation, errors along chains; formalisation against text; general understanding; System 2; rules or models |
| [18 Scale and kinds of thinking](18-scale-and-kinds-of-thinking.md) | Tools against GPT-2/3; tools for kinds of reasoning; cost of a step against tools and wires (measured); engines that reason step by step |
| [19 Memory in practice](19-memory-in-practice.md) | How WMem is filled from context and KB; irrelevant wires; going back (forks, layers); searches as tools; order in time; ingesting a document |
| [20 Narratives and documents](20-narratives-and-documents.md) | Proposed: events and their order, symbolic summaries, composition from content and instructions, text output, document wires |
| [21 Related work](21-related-work.md) | RAPTOR, GraphRAG, MemGPT, QuALITY, NarrativeQA, BookSum, MATRES, Logic-LM, Re3, SimpleNLG and more: what they did and what to take |
| [22 Training across tasks](22-training-across-tasks.md) | One recipe for any task whose solutions give steps; how each kind fits; combinations of tasks; where language models may help and how they are kept honest |
| [23 Step-by-step datasets](23-step-datasets.md) | Datasets with programs, proofs, decompositions, supporting facts or step labels, and how each maps to TWires |
| [24 Decomposition](24-decomposition.md) | Long tasks: split, solve each part in its own machine, check locally, compose; why checks, not splitting, give reliability; general skill or domain knowledge |
| [25 Knowledge](25-knowledge.md) | What the project family already has (46 knowledge worlds, YAGO imported in full); a measured import; complex facts as wires; semantic-web standards; importers as mappings |
| [26 What blocks an iteration](26-blockers.md) | The blockers, most blocking first, and what removes each; a correction: reuse the library's planner and composer |
| [27 Brought over from goal-to-tool](27-from-goal-to-tool.md) | The RDF importer, the Wikidata property vocabulary, the knowledge-world catalog, 60 reasoning tools, a FinQA audit: what came over, how it maps to TWires, what stayed behind, what goal-to-tool's results teach |
| [28 Meaning in memory](28-meaning.md) | Tying pronouns and connectives, lifting syntax wires to statements, goals and preferences, step by step: what syntax keeps and lacks, the proposed wires and TWires, what semantic-goal contributes, labels, how to judge it |
| [29 Teaching a TWire](29-teaching-a-twire.md) | The skill `teach-twire` and `wirevm/teach/`: from a plugin and a small spec of templates to verified traces, data gates, a fine-tuned model and benchmark examples, on CPU with no language model; measured on two new TWires; the limits |

## What was run

| Experiment | Question | Result |
| --- | --- | --- |
| [E1](../../experiments/README.md#e1-the-self-learning-loop-on-a-micro-world) | Does discover-then-train work, and which kind of solution does it need? | Answer only: 60% of traces right, 71% solved. Steps and a twin: 99% right, 99.8% solved. |
| [E2](../../experiments/README.md#e2-traces-on-gsm8k) | Can traces be recovered from real problems (GSM8K, 7,473)? | Answer only: mostly shortcuts. Steps: determined for 73%. 65% of solutions use a number the question does not show in digits. |
| [E1b](../../experiments/README.md#e1b-how-many-examples-a-new-combination-needs) | How many solved examples does a new combination of steps need? | None: 0%. Five: 71% to 100%. Twenty: 100%. |
| [E4](../../experiments/README.md#e4-a-rule-engine-behind-one-twire) | Can an engine be one instruction, learned in the loop? | Trained on grandparent questions only: sibling and uncle questions, never seen, 100%; arithmetic unchanged. |
| [E5](../../experiments/README.md#e5-thinking) | Do variants, checks and a vote help? Can it learn from them without answers? | 2 to 7 points over the first choice; answers with support of 0.8 or more are right 97% to 100%; self-training without a real check mostly fails. |
| [E3](../../experiments/README.md#e3-kb-lookup) | Does a bounded lookup stay fast as the KB grows? Which words does a tolerant lookup find? | 32 microseconds at 100 thousand and at 5 million wires. Inflected forms: 0% exact, 84% with the two string stages. |
| [E2 with an imported KB](../../experiments/README.md#e2-traces-on-gsm8k) | How many GSM8K problems have all their constants once the knowledge worlds are imported, with nothing written by hand? | 61.7% (35.0% with no constants, 72.3% with a hand lexicon, 73.6% with both). |
| [Teaching a TWire](29-teaching-a-twire.md#what-was-measured) | How many generated problems does a new TWire need, and does the old model keep what it knew? | 20 to 50 problems with contrast problems: 93% to 100% on other numbers and other words, for two new TWires; old families unchanged with replay (99.8%), down to 92.5% without. A wording never trained on: 74% for one TWire, 0% for the other, and more examples do not help. |
| Checks | Are the circuits and contracts real SOP Lang? | 3,600 micro-world circuits pass soplang-nlu's `validateSyntax`; `schemas/wirevm.sop` and a run load in sopworld; TWires run as sopworld actions. |
