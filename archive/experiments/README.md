# Experiments

We tested [toolVSS](e42_toolvss/README.md) on session memory, catalog queries and reply selection.<br>
The model handled 100/100 simulated catalog triples but only 9/100 memory pairs with unfamiliar questions.<br>
Keep toolVSS local. See the [current results](../experiments.md) before the historical runs below.

For the DGX Spark dialogue runs see [DS34](../docs/specs/DS/DS34-chat.md), [commands](../spark/README.md)
and [results](e9_text/). These include free generation, ranking, reference replay and VSA recovery.

Earlier CPU runs used two cores without a GPU. Each experiment writes a JSON file that is kept here; every number below is
copied from one. On 2026-12-13 every experiment that reads text (E1 and its parts, E4, E5, E6, G1) was run again
on circuits read by soplang-nlu, after the hand-written circuits were removed; E2 and E3 read no text and stand
as run on 2026-12-12. Commands: [the plan](../docs/specs/DS/DS08-plan.md#running-what-exists).

E1 to E7 were measured with M0, the first model, which looked at a list of hints written by hand, and E5 with
checks written by hand. Both are archived in `experiments/baseline_m0/` so these experiments still run; the
machine itself no longer has them. E8 is the first measurement of the machine as it is now.

## E1. The self-learning loop on a micro-world

`e1_toy/run.py`, results `e1_toy/results-seed1.json`, `results-seed2.json`. About two minutes per seed.

**Question.** Does discover-then-train work end to end, and which kind of solution does it need?

**Setup.** 13 families of word problems of one to three operations (`wirevm/toy.py`): adding, taking away,
boxes of things, sharing, two-step combinations, and four families that need a number from the knowledge base
(a dozen, a week, a pair). Half of the problems carry a sentence with an unrelated number. The knowledge base
holds traps (a day has 24 hours). The generator writes text only; the circuit of every problem is what
soplang-nlu reads from its text (`spacy-direct`, through `wirevm/reading.py`): every text of the micro-world
gets a valid circuit, and its numbers arrive in the machine in the order of the text (2,000 of 2,000 checked).
599 or 600 training problems, 400 unseen ones of the same families. The model is the baseline M0.
"Solved" means: the model alone picks call after call on the machine and halts with the right answer.

Of the training problems, 86% have more than one functionally distinct trace of at most three operations that
reaches the answer (median 10).

| The solution gives | Traces that are the reference function (seed 1 / seed 2) | Unseen problems solved (seed 1 / seed 2) |
| --- | ---: | ---: |
| The answer only | 59.6% / 57.5% | 71.0% / 62.5% |
| The answer only, then three rounds of refinement | 78.3% / 72.8% | 80.8% / 69.5% |
| The answer and one twin | 95.2% / 93.0% | 92.5% / 89.0% |
| The answer and three twins | 100.0% / 100.0% | 93.5% / 92.5% |
| The intermediate values | 74.3% / 73.5% | 88.0% / 85.0% |
| The steps | 88.5% / 86.7% | 98.0% / 98.5% |
| The steps and one twin | 98.7% / 98.2% | 99.5% / 99.8% |
| The reference program (upper bound) | 100.0% / 100.0% | 99.5% / 99.5% |

With abstention (no call when the best one has probability under 0.5), trained on reference traces: 93.8% /
93.2% of problems answered, 99.5% / 99.7% of those right.

| Family left out of training | Unseen problems of that family solved (seed 1 / seed 2) |
| --- | ---: |
| `mul_sub` | 70.8% of 24 / 84.6% of 26 |
| `sub_mul` | 0.0% of 36 / 0.0% of 28 |
| `add_div` | 0.0% of 44 / 0.0% of 28 |
| `two_mul_add` | 0.0% of 25 / 0.0% of 30 |
| `dozen_sub` | 92.9% of 28 / 93.3% of 30 |

| Sentences with a damaged circuit, in training and testing | Unseen problems solved (seed 1 / seed 2) |
| ---: | ---: |
| 0% | 99.5% / 99.5% |
| 10% | 99.8% / 99.5% |
| 30% | 99.0% / 99.5% |
| 50% | 99.0% / 99.0% |

A damaged sentence has lost a subject or complement tie, has a relation starting at the wrong wire, or has
subject and complement exchanged. No word is lost.

**What it shows.** The loop works. The answer alone gives mostly wrong traces and a weak model; a twin or the
steps repair that; both together reach the upper bound. Right functions are not enough (three twins: 100%
right, 93% solved): the arrangement of a trace must be consistent too. The model does not compose steps it
has not seen together.

**What it does not show.** Anything about real wording. The circuits are real readings, but of template
sentences; the language is tiny; the damage test is mild.

## E1b. How many examples a new combination needs

`e1_toy/fewshot.py`, results `e1_toy/fewshot-seed1.json`, `fewshot-seed2.json`. About 2 minutes per seed.

A family is taken out of training, then k of its problems are put back. The model is trained on reference
traces and solves the unseen problems of that family alone. Seed 1 / seed 2.

| New family | Its problems in full training | 0 examples | 2 | 5 | 10 | 20 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `sub_mul` | 43 / 43 | 0.0% / 0.0% | 13.9% / 14.3% | 66.7% / 71.4% | 88.9% / 100.0% | 100.0% / 100.0% |
| `add_div` | 46 / 37 | 0.0% / 0.0% | 11.4% / 10.7% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| `two_mul_add` | 46 / 53 | 0.0% / 0.0% | 32.0% / 30.0% | 96.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| `mul_sub` | 33 / 55 | 70.8% / 84.6% | 83.3% / 88.5% | 87.5% / 96.2% | 91.7% / 96.2% | 91.7% / 96.2% |
| `dozen_sub` | 43 / 47 | 82.1% / 93.3% | 85.7% / 96.7% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |

**What it shows.** The model does not solve a combination it has never seen, and five to twenty solved
examples of it are enough. The limit is on the first choice at zero examples, not on learning.

`e1_toy/why.py` prints why one call beats another, fact by fact, with training counts
([Why this call](../docs/specs/DS/DS16-why-this-call.md)). `e1_toy/walkthrough.py` prints every input and output of training and solving for one problem
([How training works](../docs/specs/DS/DS12-training.md)). `e1_toy/show_choice.py` prints, for one unseen problem, the valid calls of every step and the model's
probabilities ([The model](../docs/specs/DS/DS05-model.md#how-the-parameters-of-a-call-are-chosen)).

## E1c. The size of the model's table

`e1_toy/table_size.py`, result `e1_toy/table-size-seed1.json`. About 1 minute. The same 600 problems with
reference traces, tables of 2^b weights, 400 unseen problems.

| Weights | Not zero after training | Unseen problems solved |
| ---: | ---: | ---: |
| 256 | 256 | 77.8% |
| 1,024 | 1,023 | 99.2% |
| 4,096 | 3,352 | 99.5% |
| 16,384 | 5,615 | 99.8% |
| 65,536 | 6,518 | 99.8% |
| 262,144 (default) | 6,741 | 99.8% |
| 4,194,304 | 6,794 | 99.8% |

About 6,790 distinct facts occur; the micro-world does not need more than a few thousand weights, and a
thousand lose little.

## E1d. Structure against words alone

`e1_toy/structure.py`, results `e1_toy/structure-seed1.json`, `structure-seed2.json`. About 1 minute per seed.
The same problems, reference traces and model; the input is the syntax circuit, each sentence's words flat in
order, or the same words shuffled (numbers keep their order).

| Input | Unseen problems solved (seed 1 / seed 2) |
| --- | ---: |
| Syntax circuits, as soplang-nlu reads them | 99.8% / 99.5% |
| Flat words, in order | 99.0% / 99.5% |
| Shuffled words | 97.2% / 98.2% |

The losses are in `mul_sub` and `sub_mul`, where two numbers of one kind must be told apart. **What it shows**:
for the learned choice on this micro-world, structure adds little over words. **What it does not show**:
structure on real sentences, and the needs of engines and checks, which read structure exactly
([Why it works](../docs/specs/DS/DS17-why-it-works.md#6-does-formalising-text-into-wires-help-or-hinder)).

## E1e. The cost of a step against tools and wires

`e1_toy/scaling.py`, result `e1_toy/scaling.json`. About 10 seconds. Copies of a two-parameter TWire; working
memory with n numbers; the time to build and score the menu once, on one CPU core.

| TWires | 5 numbers | 10 | 20 | 40 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 65 calls, 0.6 ms | 280, 0.7 ms | 1,160, 1.2 ms | 4,720, 3.5 ms |
| 16 | 185, 1.8 ms | 820, 2.3 ms | 3,440, 3.9 ms | 14,080, 10.9 ms |
| 64 | 665, 6.5 ms | 2,980, 8.6 ms | 12,560, 15.7 ms | 51,520, 49.3 ms |
| 256 | 2,585, 26.8 ms | 11,620, 33.1 ms | 49,040, 64.6 ms | 201,280, 235 ms |

The cost follows the menu, about TWires × wires². Remedies: [Scale](../docs/specs/DS/DS18-scale-and-kinds-of-thinking.md#3-more-tools-and-more-wires-make-a-step-slower-by-how-much).

## E1f. The cost of branching

`e1_toy/fork_cost.py`, result `e1_toy/fork-cost.json`. A few seconds. One `VM.fork` (thinking and discovery
branch with it) against the size of working memory: 50 wires 1 µs, 500 wires 5 µs, 5,000 wires 48 µs, 50,000
wires 1.9 ms. Layers instead of copies: [Memory in practice](../docs/specs/DS/DS19-memory-in-practice.md#3-going-back-to-an-earlier-state).

## E2. Traces on GSM8K

`e2_gsm8k_traces/analyze.py` and `exprsearch.c`, results `e2_gsm8k_traces/results/`. About 5 seconds.
Data: [openai/grade-school-math](https://github.com/openai/grade-school-math) at commit 3101c7d, MIT; not
copied into this repository.

**Question.** Can TWire traces be recovered from real problems and their solutions? No model and no reader:
the numbers of a question are taken by pattern, the reference computation from the `<<48/2=24>>` notes.

| Train, 7,473 problems | Value |
| --- | ---: |
| Solutions whose notes are all + − × ÷ arithmetic | 98.6% |
| … and are consistent and end at the stated answer (the 6,991 problems used below) | 93.6% |
| Operations per problem, mean / median | 3.75 / 3 |
| Shares of × + ÷ − | 37.3% / 29.2% / 17.1% / 16.5% |
| Operands that are numbers written in the question / earlier results / neither | 48.1% / 35.2% / 16.7% |
| Problems whose every operand is written in the question or is an earlier result | 35.0% |
| … when number words in the question may supply the rest (half, twice, a, dozen, …) | 62.9% |
| … and unit and calendar constants (week 7, hour 60, percent 100, …) | 72.3% |
| Most frequent numbers that are not in the question, by share of problems | 2 (25.9%), 3 (11.5%), 4 (6.4%), 1 (5.4%), 100 (5.1%), 5 (3.9%), 12 (3.4%), 60 (3.2%), 7 (3.1%) |

The two lexicon rows are upper bounds: they check only that some word of the question could supply the number.

**Answer only.** For the 1,779 problems (23.8%) whose reference uses only the question's numbers and at most
four operations, every functionally distinct expression of at most that size that gives the answer:

| Operations in the reference | Problems | Distinct traces, median | The reference is the only trace | A smaller, different trace exists | The smallest trace is the reference |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 18 | 1 | 61.1% | 0.0% | 76.4% |
| 2 | 773 | 2 | 49.2% | 16.6% | 63.1% |
| 3 | 631 | 10 | 7.6% | 71.2% | 23.5% |
| 4 | 357 | 108 | 0.3% | 92.2% | 7.2% |
| all | 1,779 | 4 | 24.7% | 50.9% | 38.0% |

**Intermediate values** as targets, one step at a time, leaves: the question's numbers and the earlier results.

| | Steps | The reference is the only trace | The smallest trace is the reference |
| --- | ---: | ---: | ---: |
| Steps whose operands are all in the question or earlier results | 15,461 | 56.0% | 71.1% |
| All steps, the needed constants given as leaves | 22,398 | 57.8% | 72.3% |

**Steps** (the operation and the operand values are given; open is only which wire holds a value):

| | Value |
| --- | ---: |
| Steps in which every operand value is held by exactly one wire | 54.9% |
| … or is a constant from outside the question | 83.5% |
| Problems whose whole trace is determined, up to such constants | 73.0% |
| Problems with at most four candidate traces | 90.7% |

**With an imported KB** (`--kb`, result `results/gsm8k-train-skw-kb.json`): 360 `k.number` wires projected from
sop-knowledge-worlds at `bd6f83a` by `wirevm/importers/skw.py`. Problems grounded: 61.7% from the imported KB
alone (35.0% without constants, 72.3% with the hand lexicon, 73.6% with both). Most often missing: 2 ("half" is
held as 0.5), 100 and 0.01 ("percent"). The measure compares literal values, so ×0.5 for ÷2 counts as missing.

The test split (1,319 problems) agrees: 38.6% / 65.1% / 75.1% grounded; smallest trace is the reference 35.1%;
determined up to constants 68.6%.

**What it shows.** Real solutions are short arithmetic programs; with only the answer most recovered traces are
shortcuts; with the steps, recovery is an alignment, not a search; two thirds of problems need knowledge the
question does not spell in digits.

**What it does not show.** How a reader's circuits change this (G1), or what a model learns from such traces.

## E3. KB lookup

`e3_kb_lookup/run.py`, results `e3_kb_lookup/results.json`. About 40 seconds.

**Cost.** One SQLite file, synthetic wires, labels drawn from a Zipf law, lookups of k = 8.

| Wires | Labels | File | Build | Lookup, median | Lookup, 99th percentile | Largest label: wires, lookup |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 100,000 | 10,000 | 7.7 MB | 0.3 s | 32 µs | 115 µs | 10,130; 63 µs |
| 1,000,000 | 100,000 | 79 MB | 3.8 s | 31 µs | 117 µs | 83,067; 64 µs |
| 5,000,000 | 500,000 | 407 MB | 26.3 s | 33 µs | 123 µs | 364,028; 65 µs |

**Words.** A lexicon of base labels; queries are other forms of the same words.

| Queries | Cases | exact | exact + normal | exact + normal + near | A wrong label returned |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inflected forms, written by hand (weeks, halves, berries, feet, weekly, twice, …) | 38 | 0% | 65.8% | 84.2% | 0% |
| Typing variants, by rule (a doubled or a dropped letter) | 40 | 0% | 0% | 62.5% | 0% |

**What it shows.** A bounded, index-ordered lookup costs the same at any size measured, also for a label with
hundreds of thousands of wires. String normalisation finds most regular forms; irregular forms, derived words
and synonyms need the semantic stage, which is not built.

**What it does not show.** Whether the right wire is among the k returned in a real knowledge base. That is
gate G4.

## E4. A rule engine behind one TWire

`e4_engine/run.py --sopworld <soplang-words-lib>`, results `e4_engine/results-seed1.json`, `results-seed2.json`,
`results-seed1-text-order.json`. About 35 seconds. Needs Node and a checkout of soplang-words-lib.

**Question.** Can an engine be an instruction that the model learns to call, and does the engine then do the
chaining the model cannot?

**Setup.** Family-relation problems ("Ana is the mother of Dan. Dan is the father of Mia. Who is the grandparent
of Mia?"), read by soplang-nlu like every other text. The rules are SOP Lang wires
(`worlds/kin/rules.sop`) run by sopworld behind `tool.deduce`: one rule reads the syntax wires into
`kin.parent` facts, three rules reason (grandparent, sibling, uncle). The model is trained on 700 problems:
the 13 arithmetic families and grandparent questions only (56 / 50 of them; a trace was discovered for every
one). The answer is a fact wire.

| Unseen problems | Seen in training | Solved, first choice (seed 1 / seed 2) | Solved, thinking |
| --- | --- | ---: | ---: |
| Arithmetic, 13 families | yes | 99.6% of 487 / 99.6% of 512 | 99.6% / 99.6% |
| Who is the grandparent of … | yes | 100.0% of 36 / 100.0% of 36 | 100.0% / 100.0% |
| Who is the sibling of … | never | 100.0% of 36 / 100.0% of 25 | 100.0% / 100.0% |
| Who is the uncle of … | never | 100.0% of 41 / 100.0% of 27 | 100.0% / 100.0% |

With `--text-order` (seed 1), discovery tries the nominals in text order, not from the question back. The
traces are as right, but they start from different wires in different problems:

| Unseen problems | First choice | Thinking |
| --- | ---: | ---: |
| Arithmetic, 13 families | 99.6% | 99.6% |
| grandparent | 63.9% | 88.9% |
| sibling (never seen) | 66.7% | 97.2% |
| uncle (never seen) | 34.1% | 78.0% |

**What it shows.** An engine is one more TWire; it does not disturb the rest; rules added to the engine
(sibling, uncle, a chain of two) are used without any example, because the call keeps its shape. Rules can
read the syntax wires directly. Consistent traces matter here as in E1, and thinking wins back most of what
inconsistent ones lose.

**What it does not show.** More than one sentence shape, real wording, or a rule base of real size. The rule
that reads a sentence was written for the circuit soplang-nlu gives for that sentence shape.

## E5. Thinking

`e5_think/run.py`, results `e5_think/results-seed1.json`, `results-seed2.json`. About 75 seconds per seed.

**Question.** When the first choice is not enough, do variants, checks and a vote help? Can the system learn
from what it found that way, without answers?

**Thinking against the first choice.** Five models by what their training traces were discovered from; 400
unseen problems; a beam of 6, 3 calls tried per step. Support is the probability of the runs that pass the
checks and give the winning answer, over the probability of all finished runs. Seed 1 / seed 2.

| Traces from | First choice | Thinking | Answered at support ≥ 0.5 | … right | Answered at support ≥ 0.8 | … right | Finished runs per problem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| the answer only | 72.2% / 62.5% | 75.2% / 68.0% | 70.0% / 64.0% | 94.6% / 91.4% | 51.2% / 43.5% | 99.5% / 99.4% | 9.7 / 11.0 |
| the answer and one twin | 88.2% / 89.0% | 95.0% / 93.0% | 90.2% / 91.0% | 98.6% / 96.4% | 80.8% / 79.0% | 98.8% / 97.2% | 4.1 / 5.4 |
| intermediate values | 85.8% / 81.5% | 91.8% / 89.2% | 84.0% / 79.2% | 97.6% / 96.2% | 67.8% / 52.8% | 100.0% / 97.2% | 8.8 / 8.8 |
| steps | 96.2% / 96.5% | 98.8% / 98.2% | 97.8% / 97.2% | 98.7% / 99.0% | 87.8% / 82.5% | 100.0% / 99.7% | 6.5 / 7.4 |
| reference traces | 99.8% / 99.5% | 99.8% / 99.8% | 100.0% / 99.8% | 99.8% / 100.0% | 99.2% / 99.0% | 99.7% / 100.0% | 1.7 / 1.7 |

Time per problem: first choice 2.7 to 3.3 ms, thinking 3.9 to 14.7 ms.

**Consolidation without answers.** A new family: two solved examples and a pool of its problems without
answers. Two rounds of: think about the pool, keep decisions with support ≥ 0.5 as training examples, train
again. "Right" is known to the experiment, not to the system. Seed 1 / seed 2.

| New family | Pool | First choice before | Round 1: kept, right | First choice | Round 2: kept, right | First choice |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| `two_mul_add` | 44 / 51 | 32.0% / 30.0% | 15, 8 / 19, 10 | 40.0% / 26.7% | 31, 15 / 32, 11 | 44.0% / 26.7% |
| `sub_mul` | 41 / 41 | 13.9% / 14.3% | 30, 6 / 26, 5 | 11.1% / 10.7% | 41, 9 / 41, 7 | 5.6% / 10.7% |
| `add_div` | 44 / 35 | 11.4% / 10.7% | 39, 8 / 34, 6 | 11.4% / 10.7% | 41, 8 / 35, 6 | 11.4% / 10.7% |

**What it shows.** Thinking adds 2 to 8 points over the first choice for imperfect models, and its confident
answers (support of at least 0.8) are right 97% to 100% of the time whatever the model. Learning from its own
unverified decisions does not work here: on the new combinations the model is confidently wrong, the arithmetic
checks pass, and most of what it keeps is wrong (8 of 15 right at best), so the first choice does not improve.

**What it does not show.** A strong check for arithmetic. The checks here catch nonsense, not a plausible
wrong computation.

## E6. Teaching a new TWire

`python3 -m wirevm.teach run schemas/teach/rem.sop --report experiments/e6_teach/results/rem.json` (and
`max.sop`), about two minutes each on one core once the texts are read. The whole account: [Teaching a TWire](../docs/specs/DS/DS29-teaching-a-twire.md).

Two TWires the machine did not have, remainder (`tool.rem`) and maximum (`tool.max`), each taught from a tool module
and a spec of text templates (`schemas/teach/`): problems generated with twins and contrast problems, every text
read by soplang-nlu (all of them got a valid circuit), traces found by the existing search and verified by
replay, 20 data gates, the base model fine-tuned with replay of old examples. Two seeds in the curve.

| | tool.rem | tool.max |
| --- | ---: | ---: |
| Held-out numbers and held-out words, needs the TWire, after fine-tuning on all 590 or 598 problems | 100% | 100% |
| The same at 20 new problems | 93.9 to 96.4% | 100% |
| The same at 50 new problems | 99 to 100% | 100% |
| Contrast problems solved (the TWire must not be used), at 10 to 500 new problems | 98.5 to 100% | 100% |
| Without contrast problems in training: contrast solved | 3 to 51% | 0 to 45.2% |
| Old families, before → after fine-tuning with replay | 99.5 → 99.5 | 99.5 → 99.5 |
| Old families without replay, at 500 new problems | 88.8, 93.5 | 98.2, 92.5 |
| A wording never trained on, needs the TWire, final model | 0% | 11.1% |
| The same in the curve, 10 to 500 new problems, two seeds | 0 to 41.4% | 10 to 93.3% |

The first spec of each is kept with its report (`rem-v1-confounded`, `max-v1-stopped`): in one, divisibility
alone separated the problems that need the TWire from the contrasts, and a probe showed it; in the other, a
contrast the model cannot learn stopped the run at an evaluation gate (contrast problems solved 74.3% and
55%, where 90% is needed).

## E7. Wires as VSA points

`python3 experiments/e7_vsa/run.py --seed 1 --hidden 128 --epochs 10 --out experiments/e7_vsa/results-seed1.json`
(and `--seed 2`); about 19 minutes per seed. The whole account: [VSA points](../docs/specs/DS/DS31-vsa-points.md).

The micro-world of E1, the same problems, circuits and verified traces. Every wire is turned into a point by a
generic encoder (no wire type, no key name); the next call is the legal call nearest to a predicted point.
Unseen problems solved, seed 1 / seed 2:

| Model | Reference traces | Steps and a twin |
| --- | ---: | ---: |
| M0 (hand-made features) | 99.5% / 99.5% | 99.5% / 99.8% |
| VSA, linear | 95.8% / 98.2% | 96.2% / 98.0% |
| VSA, a small network, step by step | 98.5% / 99.8% | 93.5% / 99.8% |
| VSA, a small network, the whole plan from the problem as read | 99.8% / 100.0% | 98.5% / 99.5% |

A family left out of training: where M0 transfers (`mul_sub` 70.8% / 84.6%, `dozen_sub` 92.9% / 93.3%), the
VSA models mostly do not (0% to 50%); the three families M0 does not solve stay at 0% to 14%.

## E8. Three architectures on one shared dataset

`python3 -m wirevm.datasets build --name mix-v1` (once), then
`python3 experiments/e8_architectures/run.py --seed 1` (and `--seed 2`); about six minutes per seed. The whole
account: [Three architectures](../docs/specs/DS/DS32-three-architectures.md).

No rule written by hand: the model knows no key and no wire type, and no check judges an answer. One dataset of
2,837 problems of five kinds (arithmetic, lookups, remainders, comparisons, deductions), every label verified by
running it. **Search** chooses the next call and can go back; **Step** chooses the next call and never goes
back (the same model); **Plan** decides every call from the problem as read. Problems solved, seed 1 / seed 2:

| Kind / part | Search | Step | Plan |
| --- | ---: | ---: | ---: |
| trained families, new problems (five kinds) | 96.6% to 100% | 96.1% to 100% | 98.0% to 100% |
| remainder, other words | 89.2% / 89.9% | 89.2% / 89.9% | 87.8% / 90.5% |
| comparison, other words | 92.6% / 91.9% | 92.6% / 91.9% | 98.0% / 95.3% |
| remainder, a way of asking never trained on | 23.3% / 29.3% | 24.0% / 29.3% | 64.0% / 34.7% |
| comparison, a way of asking never trained on | 28.7% / 40.0% | 28.7% / 40.0% | 44.0% / 56.0% |
| arithmetic, a family never trained on (`mul_sub`) | 22.0% / 50.0% | 23.0% / 53.0% | 1.0% / 1.0% |
| deduction, a relation never trained on (`uncle`) | 0% / 0% | 0% / 0% | 4.0% / 2.0% |

Time per problem: Search 35 to 38 ms, Step 17 ms, Plan 18 ms. Without a check, going back changes nothing and
costs twice the time. Plan is better on a new way of asking and fails a new combination of operations.

## E9. Text in, text out

`python3 -m wirevm.textdata build --name text-v1 --gsm8k ../grade-school-math/grade_school_math/data` (5 minutes:
soplang-nlu reads 68,402 sentences), then `python3 -m wirevm.wirelm train --data text-v1 --tasks realize --size tiny
--epochs 4 --out runs/wirelm/realize-tiny` (44 minutes, needs PyTorch) and `python3 -m wirevm.wirelm eval --data
text-v1 --model runs/wirelm/realize-tiny --limit 1000`. The design: [Text out](../docs/specs/DS/DS33-text-out.md);
the runs at scale: [spark/](../spark/README.md).

| Question | Result |
| --- | --- |
| Words of a GSM8K question kept in its circuit | 99.93% of 342,528 (only punctuation and spacing are not kept) |
| Circuits and texts through tokens and back | exact: 7,471 of 7,471 circuits, 7,473 of 7,473 texts |
| A circuit against its text, in tokens | about 5 times longer (median 252 against 52) |
| Sentences whose words come back in order by following the wires | 60.9% of 1,000 test sentences (21.1% of whole questions) |
| The same with a tiny learned realiser (2.4M numbers, CPU) | 33.8% in order, 21.7% exactly: worse than following the wires |

The tiny realiser skips a word, closes the sentence, then has to put the skipped words after the stop. The next
realiser points to the circuit's words and corrects the wire order instead of writing words; the other tasks
(`document`, `continue`, `explain`) were only run end to end here; their numbers will come from the DGX Spark.

## G1 with a reader of soplang-nlu

`tools/read-problems.mjs` with the `spacy-direct` strategy of soplang-nlu, then `g1_reader/coverage.py`; result
`g1_reader/results-spacy-direct-gsm8k-train.json`. About four minutes for the reading.

All 7,473 GSM8K training questions were read by soplang-nlu: its sentence cutting, the `spacy-direct` strategy
(a dependency parse by spaCy's `en_core_web_sm`, corrected and written as a circuit of the syntax schema), and
its own check `validateSyntax`. This is one of the library's readers; its trained readers (`brainvss`, `rvss`,
`combvss`) need models that are not in its repository and were not run.

| | Value |
| --- | ---: |
| Questions with a valid circuit | 7,471 of 7,473 |
| Numbers written in digits in the question that become `vm.num` wires | 94.3% |
| Digit operands of the reference solutions that are `vm.num` wires | 95.3% |
| Problems in which every digit operand of the reference is a `vm.num` wire | 93.4% |
| Reading time, median per question | 13 ms |

The numbers most often missed are small ones (1, 3, 4, 5, 2): the loader (`wirevm/tools/perceive.py`) lifts the
numbers that stand in nominals, and this reader puts some numbers elsewhere (a modifier of a clause, a word of
a verb group). That is the next thing the gate asks to be fixed: in the loader, or by a reader that places
them in nominals. On the micro-world, 2,000 of 2,000 texts are read and every number is lifted, in order.

## Checks

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests -p 'test_*.py'` | 37 tests pass, 3 skipped; with `SOPWORLD_ROOT=<soplang-words-lib>` all 40 pass. They run on the readings kept in `readings/tests.jsonl.gz` (4,354 texts read by soplang-nlu), so they need neither Node nor a parser; 5 of them enforce the two rules of [Core and tools](../docs/specs/DS/DS30-core-and-tools.md) |
| `wirevm.reading` on 2,000 micro-world texts | 2,000 of 2,000 read by soplang-nlu's `spacy-direct` (soplang-nlu at cebe683, spaCy 3.8.21, `en_core_web_sm` 3.8.0); every number lifted, in the order of the text |
| `node tools/check-schemas.mjs <soplang-words-lib> schemas/wirevm.sop <soplang-nlu>/schemas/syntax/schema.sop schemas/proposed/meaning.sop -- schemas/proposed/meaning-example.sop` | the proposed meaning contracts load; a text with three pronouns and a connective is accepted with its ties and lifted statements; a value outside an enumeration is refused |
| the same, adding `schemas/proposed/narrative.sop` and `narrative-example.sop` | the proposed narrative contracts load on top of the meaning wires; an example run with events (`meaning.fact`), order, a summary point, a composed document and its text is accepted |
| the same, adding the knowledge worlds' `k.procedures/schema.sop`, `schemas/proposed/decomposition.sop` and `decomposition-example.sop` | the proposed decomposition contracts load; a goal split by a `k.procedures` method into two checked subgoals, each asking a `meaning.ask`, is accepted |
| `node tools/check-with-sopworld.mjs <soplang-words-lib>` | `schemas/wirevm.sop` loads; a run is accepted; a dangling reference and an undeclared parameter are refused; `tool.mul` and `tool.add` run as sopworld actions and give 72 (soplang-words-lib at 5384940) |

## E10. Assistant turns

[Design, evidence and limitations](../docs/specs/DS/DS35-assistant.md) · [commands](../spark/README.md#e10-assistant)
· [review results](e10_chat/reviews.json). This includes exploratory models with a pretrained semantic
encoder. Free generation, exact recall and conditional prediction use different tests.

## E11. VSA-only pretraining

[Scale measurements](e11_scale/) and [commands](../spark/README.md#e11-vsa-only-pretraining).
The predictor starts from random weights and uses no external semantic features. Frozen-reader
circuits feed the predictor. Keep the same decoder when measuring changes in free generation.
