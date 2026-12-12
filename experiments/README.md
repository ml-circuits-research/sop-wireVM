# Experiments

Run on 2026-12-12 on a 2-core CPU without a GPU. Each experiment writes a JSON file that is kept here; every
number below is copied from one. Commands: [the plan](../docs/vision/08-plan.md#running-what-exists).

## E1. The self-learning loop on a micro-world

`e1_toy/run.py`, results `e1_toy/results-seed1.json`, `results-seed2.json`. About 80 seconds per seed.

**Question.** Does discover-then-train work end to end, and which kind of solution does it need?

**Setup.** 13 families of word problems of one to three operations (`wirevm/toy.py`): adding, taking away,
boxes of things, sharing, two-step combinations, and four families that need a number from the knowledge base
(a dozen, a week, a pair). Half of the problems carry a sentence with an unrelated number. The knowledge base
holds traps (a day has 24 hours). Every problem has its circuit in the syntax schema, written by the
generator; 3,000 of them were checked with soplang-nlu's `validateSyntax` (`tools/check-toy-circuits.mjs`):
all valid. 599 or 600 training problems, 400 unseen ones of the same families. The model is the baseline M0.
"Solved" means: the model alone picks call after call on the machine and halts with the right answer.

Of the training problems, 86% have more than one functionally distinct trace of at most three operations that
reaches the answer (median 10).

| The solution gives | Traces that are the reference function (seed 1 / seed 2) | Unseen problems solved (seed 1 / seed 2) |
| --- | ---: | ---: |
| The answer only | 59.6% / 57.5% | 71.2% / 62.5% |
| The answer only, then three rounds of refinement | 75.8% / 72.7% | 80.0% / 69.5% |
| The answer and one twin | 95.2% / 93.0% | 91.5% / 87.5% |
| The answer and three twins | 100.0% / 100.0% | 93.8% / 92.5% |
| The intermediate values | 74.3% / 73.5% | 87.2% / 85.5% |
| The steps | 88.5% / 86.7% | 97.5% / 98.0% |
| The steps and one twin | 98.7% / 98.2% | 99.8% / 99.8% |
| The reference program (upper bound) | 100.0% / 100.0% | 99.8% / 99.8% |

With abstention (no call when the best one has probability under 0.5), trained on reference traces: 93.8% /
93.5% of problems answered, 99.7% / 99.7% of those right.

| Family left out of training | Unseen problems of that family solved (seed 1 / seed 2) |
| --- | ---: |
| `mul_sub` | 62.5% of 24 / 76.9% of 26 |
| `sub_mul` | 0.0% of 36 / 0.0% of 28 |
| `add_div` | 2.3% of 44 / 0.0% of 28 |
| `two_mul_add` | 0.0% of 25 / 0.0% of 30 |
| `dozen_sub` | 82.1% of 28 / 80.0% of 30 |

| Sentences with a damaged circuit, in training and testing | Unseen problems solved (seed 1 / seed 2) |
| ---: | ---: |
| 0% | 99.8% / 99.8% |
| 10% | 99.0% / 100.0% |
| 30% | 99.5% / 98.2% |
| 50% | 99.5% / 98.8% |

A damaged sentence has lost a subject or complement tie, has a relation starting at the wrong wire, or has
subject and complement exchanged. No word is lost.

**What it shows.** The loop works. The answer alone gives mostly wrong traces and a weak model; a twin or the
steps repair that; both together reach the upper bound. Right functions are not enough (three twins: 100%
right, 93% solved): the arrangement of a trace must be consistent too. The model does not compose steps it
has not seen together.

**What it does not show.** Anything about real text. The circuits come from templates, not from the reader;
the language is tiny; the damage test is mild.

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

## G1 script, with the stand-in reader

`g1_reader/coverage.py`, result `g1_reader/results-flat-reader-gsm8k-train.json`.

The gate itself needs soplang-nlu's trained reader. What was run: all 7,473 GSM8K training questions through
soplang-nlu's real `createReader` (sentence cutting, id renaming, `validateSyntax`) with `tools/flat-reader.mjs`,
which puts the words of a sentence, as soplang-nlu's tokeniser cuts them, into one nominal.

| | Value |
| --- | ---: |
| Questions with a valid circuit | 100% |
| Numbers written in digits in the question that become `vm.num` wires | 99.7% |
| Problems in which every digit operand of the reference is a `vm.num` wire | 99.7% |

The first run on 500 questions gave 95.8% for the last row; the misses showed how the tokeniser cuts numbers
("20,000" as two words, "22kg", "3rd", "10:45" as one), and the lifting rule in `wirevm/vm.py` was fitted to
it. This is what the gate is for.

## Checks

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests -p 'test_*.py'` | 16 tests pass |
| `node tools/check-toy-circuits.mjs <soplang-nlu> cases.json` | 3,000 of 3,000 micro-world circuits valid (soplang-nlu at cebe683) |
| `node tools/check-with-sopworld.mjs <soplang-words-lib>` | `schemas/wirevm.sop` loads; a run is accepted; a dangling reference and an undeclared parameter are refused; `tw.mul` and `tw.add` run as sopworld actions and give 72 (soplang-words-lib at 5384940) |
