[Specifications](../README.md) › DS23 Step-by-step datasets

# Datasets with step-by-step reasoning that can become TWire traces

> **DS23.** Reference; one converter (GSM8K) and one audit (FinQA) exist.
> **Requirements:** [UR-34](../UR.md#ur-34-datasets-of-step-by-step-thinking), [UR-33](../UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination), [UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools) · **Functions:** [FS-20](../FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination) · **Qualities:** —

## Abstract: the request, in the owner's words

> "Where we find datasets of step-by-step thinking that could be translated into tools: it would be ideal to have as many of them as possible." ([UR-34](../UR.md#ur-34-datasets-of-step-by-step-thinking))

This page: public datasets whose solutions give more than the answer (steps, programs, proofs, decompositions,
supporting facts, step labels), what each gives, how it would map to TWires, and its state of checking. Facts
marked *checked* were read from the paper or the dataset page on 2026-12-13; the rest is from memory. **Confirm
the size, the format and the licence of every dataset at intake**, with the source-intake procedure of the
project family; only GSM8K was downloaded and used here.

## 1. With programs or formal steps: the easiest to translate

| Dataset | Gives | Size | Maps to | Notes |
| --- | --- | --- | --- | --- |
| **GSM8K** ([openai/grade-school-math](https://github.com/openai/grade-school-math)) | worked solutions with calculator notes `<<48/2=24>>` | 7,473 train, 1,319 test *(used here)* | arithmetic TWires, `tool.kb-find` for constants | MIT *(checked)*; E2 measured it |
| **MathQA** ([Amini et al., 2019](https://arxiv.org/abs/1905.13319)) | AQuA problems annotated with operation programs *(checked)* | 37,259 problems; 58 operations in its formal language; 5.3 operations per problem on average *(checked)* | one TWire per operation that is needed; the program fixes the trace | its 58 operations are a ready list of TWire candidates |
| **FinQA** ([Chen et al., 2021](https://arxiv.org/abs/2109.00122)) | questions over financial reports (tables and text) written by experts, with gold reasoning programs *(checked)* | 8,281 *(checked)* | table-cell lookup plus arithmetic | tables as KB wires |
| **KQA Pro** ([Cao et al., 2022](https://arxiv.org/abs/2007.03875)) | questions over a knowledge base, each with a program in KoPL and a SPARQL query *(checked)* | about 120,000 questions *(checked)* | `tool.kb-find`, `tool.kb-follow`, filter, count, compare | the best source for KB TWires with several hops |
| **CLEVR** ([Johnson et al., 2017](https://cs.stanford.edu/people/jcjohns/clevr/)) | questions about synthetic scenes, each as a functional program executable on the scene graph; scene graphs given *(checked)* | 699,989 training questions *(checked)* | the scene graph as KB wires; query, count, compare functions | images not needed: the scene graphs alone are a symbolic world; CoGenT tests new combinations *(checked)* |
| **Break** ([Wolfson et al., 2020](https://github.com/allenai/Break)) | questions with their decomposition (QDMR): the ordered list of steps needed to answer *(checked)* | 83,978 questions from 10 datasets over text, images and databases *(checked)* | subgoal wires; operations select, project, filter, aggregate, compare | trains the decomposition of questions, not their answers |
| MAWPS, ASDiv, SVAMP | small word problems with an equation | about 3,300, 2,300, 1,000 *(from memory)* | arithmetic | close to the validation target; SVAMP tests sensitivity to wording |
| Spider, WikiSQL | questions over databases with SQL | *(from memory)* | relational TWires (select, join, aggregate) | — |

## 2. With proofs or rule chains: for engines

| Dataset | Gives | Size | Maps to | Notes |
| --- | --- | --- | --- | --- |
| **ProofWriter** ([Tafjord et al., 2021](https://arxiv.org/abs/2012.13048)) | facts, rules and questions in language, with proofs of the answers; also abductive statements *(checked)* | *(confirm)* | `tool.deduce`; proofs as the engine's proofs | proof depth can be controlled: tests chains longer than in training |
| **CLUTRR** ([Sinha et al., 2019](https://arxiv.org/abs/1908.06177)) | short stories about families; infer a kinship relation; the logical rules must be induced *(checked)* | *(confirm)* | `tool.deduce` with kinship rules; the E4 world at a larger scale | tests held-out combinations of rules and robustness to noise facts *(checked)* |
| **EntailmentBank** ([Dalvi et al., 2021](https://arxiv.org/abs/2104.08661)) | multistep entailment trees from known facts through intermediate conclusions to the answer *(checked)* | 1,840 trees, with a corpus of facts *(checked)* | `tool.deduce` over sentence-level premises | explanation as a tree: our proofs in the same shape |
| FOLIO, PrOntoQA | first-order logic stories and questions; FOLIO with formulas | *(from memory)* | an engine with first-order rules | used by Logic-LM |
| bAbI | 20 synthetic tasks with supporting facts | *(from memory)* | `tool.ctx-find`, simple engines | small and old; a unit test for context memory |

## 3. With decompositions or supporting facts: for multi-hop over text

| Dataset | Gives | Size | Maps to | Notes |
| --- | --- | --- | --- | --- |
| **MuSiQue** ([Trivedi et al., 2022](https://arxiv.org/abs/2108.00573)) | multi-hop questions built by composing connected single-hop questions; unanswerable contrast versions *(checked)* | 25,000 questions of 2 to 4 hops *(checked)* | sub-question subgoals, `tool.ctx-find` per hop | built to resist shortcuts: a single-hop model loses 30 F1 points *(checked)*; also the model for building combined problems |
| HotpotQA | two-hop questions with supporting sentences | *(from memory)* | `tool.ctx-find` | MuSiQue reports it is often solvable by shortcuts |
| StrategyQA | yes/no questions with a decomposition into steps | *(from memory)* | subgoals plus KB lookups | implicit steps: common sense |
| 2WikiMultihopQA | multi-hop questions with evidence triples | *(from memory)* | `tool.kb-follow` | evidence as KB facts |
| MetaQA | questions of 1 to 3 hops over a movie KB | *(from memory)* | `tool.kb-follow` | simple multi-hop KB |

## 4. With step-level judgements: for checks, not traces

| Dataset | Gives | Size | Use |
| --- | --- | --- | --- |
| **PRM800K** ([Lightman et al., 2023](https://github.com/openai/prm800k)) | human labels of correct and incorrect steps in model-written solutions to MATH problems *(checked)* | 800,000 step labels over 75,000 solutions to 12,000 problems *(checked)* | train a step verifier for thinking; find where a solution goes wrong |
| MATH, AQuA-RAT | solutions or rationales in free text | *(from memory)* | a language model turns them into steps, verified by replay ([Training](DS22-training-across-tasks.md#4-where-language-models-may-help-and-how-they-are-kept-honest)) |

## 5. For documents, order and summaries

| Dataset | Gives | Use | Details |
| --- | --- | --- | --- |
| MATRES | event pairs labelled by order of start points | reading rules for `event.before` | [Related work](DS21-related-work.md#2-benchmarks-for-long-texts-and-narratives) |
| BookSum | human summaries of novels, plays and stories at three levels | `tool.summarize` alignment and evaluation | same |
| QuALITY, NarrativeQA | questions on long passages and whole books | top-down retrieval and summaries | same |

## 6. Making datasets ourselves

Generated worlds give programs, twins and contrast questions for free, with exact answers: the micro-world here
(arithmetic, family relations), and, in the same way, CLEVR-like scenes, CLUTRR-like families, timelines of
events, tables. They are the first step for every new TWire: a generated family of problems that needs it,
before real data ([Plan](DS08-plan.md)).

## Order of intake, proposed

1. **MathQA** and **SVAMP**: more arithmetic, with programs; extends E1/E2 directly.
2. **CLUTRR** and **ProofWriter**: the engine path at scale; held-out rule combinations.
3. **KQA Pro** and **CLEVR scene graphs**: KB TWires with several hops; composition tests.
4. **MuSiQue** and **Break**: decomposition and multi-hop over text.
5. **FinQA**: tables.
6. **PRM800K**: a step verifier for thinking.
