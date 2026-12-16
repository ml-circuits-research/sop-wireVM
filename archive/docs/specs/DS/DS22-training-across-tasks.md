[Specifications](../README.md) › DS22 Training across tasks

# Training on many kinds of tasks, and on their combinations

> **DS22.** The recipe is specified and practised on the micro-world and GSM8K.
> **Requirements:** [UR-33](../UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination), [UR-34](../UR.md#ur-34-datasets-of-step-by-step-thinking), [UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools) · **Functions:** [FS-20](../FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination) · **Qualities:** [NFS-04](../NFS.md#nfs-04-training-data-of-quality-cheap-and-fast-on-cpu)

## Abstract: the request, in the owner's words

> "In general, insist on describing clearly how we do the training on as many types of tasks as possible, and for combining them. The LLMs are allowed to help, but ideally, where it is possible, the labelling is done symbolically, by searches, on CPU." ([UR-33](../UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination))

This page: one recipe that trains the machine on any kind of task whose solutions give steps; how each kind of
task fits it; how combinations of tasks are trained and tested; and where language models may help. The rule
throughout: **labels (traces) are made symbolically, by search on CPU, and verified by execution; a language
model may propose, never decide.** Datasets: [Step-by-step datasets](DS23-step-datasets.md).

## 1. The recipe, the same for every kind of task

| # | Stage | Input | Output | Where it runs |
| --- | --- | --- | --- | --- |
| 1 | **Read** | the task's text (question, story, document) | syntax circuits, numbers lifted, wires of a table or scene if there is one | soplang-nlu; CPU |
| 2 | **Translate the annotation** | what the dataset gives beyond the answer: steps, a program, a proof, a decomposition, supporting facts | *constraints* on the trace: which TWire calls, with which values or wires, in which order | a converter per dataset, written once; CPU |
| 3 | **Discover** | the machine loaded with the task, the constraints | a trace of calls that satisfies them | search ([Self-learning](DS04-self-learning.md)); CPU, one problem per core |
| 4 | **Verify** | the trace | accepted only if a fresh machine replays it to the dataset's answer | the machine; CPU |
| 5 | **Guard against shortcuts** | the trace | kept only if it also holds on twins, contrast questions or held-out variants | the machine; CPU |
| 6 | **Make examples** | verified traces | (menu, call taken) per step | featurizer; CPU |
| 7 | **Train** | examples | the model file | CPU for M0, GPU for neural models |
| 8 | **Evaluate in closed loop** | held-out tasks, held-out combinations | solved, answered at an abstention level, right among answered | the machine; CPU |
| 9 | **Refine** | tasks without a found trace | new traces, found with the model's help, verified as in 4 and 5 | CPU, GPU |

Stages 2 to 5 are where the labels come from. None of them needs a language model, and all of them parallelise
per problem: the DGX Spark's 20 CPU cores do discovery while its GPU trains.

## 2. How each kind of task fits

| Kind of task | What a solution gives | TWires | How discovery works | Exact check | State |
| --- | --- | --- | --- | --- | --- |
| Arithmetic word problems | steps (GSM8K) or operation programs (MathQA) | arithmetic, `tool.kb-find` | align each step's values with wires; fingerprints and twins for the rest | answer; twins | built; E1, E2 |
| Numbers in tables and text | reasoning programs (FinQA) | `tool.table-cell` (to build), arithmetic | each program argument is a cell or a number of the text: alignment | answer | proposed |
| Questions over a KB, several hops | programs (KQA Pro's KoPL), SPARQL | `tool.kb-find`, `tool.kb-follow`, count, compare (to build) | translate each program function into a TWire call: no search | execute against the KB | proposed |
| Questions over a scene | functional programs over a scene graph (CLEVR) | the scene graph as KB wires; filter, relate, count, compare | translate the program | execute against the scene graph | proposed; a pure sandbox for composition |
| Decomposing a question | QDMR steps (Break) | the decomposition as subgoal wires | align each step with an operation | the decomposition's answers, where the source has them | proposed |
| Multi-hop over text | sub-questions and supporting paragraphs (MuSiQue, HotpotQA) | `tool.ctx-find` over paragraphs, sub-question subgoals | supporting facts fix which statements a lookup must bring | each sub-answer and the final answer | proposed |
| Rule reasoning | proofs (ProofWriter), rule chains (CLUTRR) | `tool.deduce` over an engine | try the engine call; the proof must use the stated premises | answer and proof | built for one rule set; E4 |
| Explanations | entailment trees (EntailmentBank) | `tool.deduce`, premises as wires | the tree fixes premises and intermediate conclusions | the tree | proposed |
| Order of events | relations between events (MATRES) | `tool.events`, `event.before` | not a trace: labels for the reading rules that write `event.before` | agreement with the labels | proposed |
| Summaries by level | human summaries per paragraph, chapter, book (BookSum) | `tool.summarize` | align each reference sentence with the events and sentences it rests on, by overlap | coverage of the aligned wires | proposed |
| Writing to a structure | documents of the wanted kind, read backwards | `tool.compose`, `tool.realize` | search over selection, grouping, order choices that reproduce the document's plan | structure, grounding, length | proposed ([Narratives](DS20-narratives-and-documents.md#8-writing-a-book-or-an-article-granular-disciplined-trainable)) |
| Judging steps | step-level correct / incorrect labels (PRM800K) | none: they train checks | not traces: examples for a step verifier used by thinking | agreement with the labels | proposed |

For a new kind of task the work is always the same three things: the TWires it needs (contracts in the schema),
a converter from its annotation to constraints, and the check.

## 3. Combinations of tasks

Combining has four parts, each with a mechanism and a measurement.

| Part | Mechanism | Measured so far |
| --- | --- | --- |
| **One model for several kinds** | one menu that holds the TWires of all kinds; training on the union of their examples | arithmetic and family relations in one model: no loss on arithmetic (E4) |
| **Problems that combine kinds** | built symbolically by composition: the answer of one task becomes an input of the next (MuSiQue builds multi-hop questions this way from single-hop ones; the micro-world's two-step families are built this way) | — |
| **Traces of combined problems** | discovered by chaining: the trace of the first part is found, its result becomes a wire, the second part is discovered from it; no joint search | — |
| **Held-out combinations as the test** | train on some combinations, test on others never seen (CLUTRR tests held-out combinations of rules; CLEVR's CoGenT tests new combinations of attributes) | new combinations of arithmetic steps: 0% without examples, 71% to 100% with five (E1b) |

What makes combinations work, from what was measured: **the model needs a few examples of each combination**
(E1b), **unless an engine does the combining** (E4: new rule chains needed no example). Hence three rules for
growing the system:

1. Exact composition belongs in engines: rules chain inside one call.
2. Frequent combinations become macro TWires, found by compressing traces: one call for a known sub-plan.
3. The remaining combinations are generated symbolically, a few examples each, and trained as a curriculum:
   single kinds first, then pairs, then longer chains.

## 4. Where language models may help, and how they are kept honest

| Help | Example | Kept honest by |
| --- | --- | --- |
| Turning free-text rationales into steps | MATH solutions, AQuA-RAT rationales: the model proposes steps | the steps are discovery constraints; only a trace that replays to the answer is kept |
| Writing twins and contrast variants | the same problem with other numbers or names | the variant's answer is computed by the machine from the reference trace, not taken from the model |
| Proposing reading rules | "this sentence shape means `kin.parent`" | the rule is run on annotated data and kept only if it agrees |
| Proposing a decomposition when none is given | sub-questions for a multi-hop question | each sub-answer must be found and the final answer reached |
| Fluency of output text | style of a composed document | read back with soplang-nlu and compared with the wires |
| Judging what has no exact check | whether a text reads well | kept apart from the exact checks; never a training label for traces |

Everything a language model produces enters as a **proposal**. It becomes a label only after the machine
verified it, symbolically, on CPU.

## 5. Budget, as an estimate

Discovery with steps is an alignment: milliseconds per problem (E2: all of GSM8K in seconds). Discovery
through an engine is a few calls of 5 to 10 ms (E4). Translating a program (KQA Pro, CLEVR, FinQA) needs no
search at all. So the labels for hundreds of thousands of problems cost CPU minutes to hours, not GPU days;
the expensive parts are reading (about 0.65 s per text with brainVSS) and training neural students.
