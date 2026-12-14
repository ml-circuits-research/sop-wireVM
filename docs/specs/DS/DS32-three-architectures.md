[Specifications](../README.md) › DS32 Three architectures

# Three architectures, no hand-written rules, one shared dataset

> **DS32.** Built and measured (E8): no hand-written rule, one shared dataset, three architectures.
> **Requirements:** [UR-49](../UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire), [UR-17](../UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm), [UR-07](../UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-16](../UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm), [UR-33](../UR.md#ur-33-training-on-as-many-types-of-tasks-as-possible-and-on-their-combination), [UR-43](../UR.md#ur-43-quality-training-data-cheap-and-fast-on-cpu-a-skill-for-teaching-tools), [UR-48](../UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-19](../UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating) · **Functions:** [FS-04](../FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire), [FS-07](../FS.md#fs-07-training-the-model-on-verified-steps), [FS-24](../FS.md#fs-24-one-shared-verified-dataset), [FS-25](../FS.md#fs-25-three-architectures-search-step-plan) · **Qualities:** [NFS-16](../NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code)

## Abstract: the request, in the owner's words

> "Take out any rules and hardcoding and compare the three architectures. In my mind we have: 1. a rather complex architecture of next-wire prediction with backtracking, 2. next-wire prediction with VSA, 3. next-circuit prediction (more wires at once) with VSA. I would prefer that the initial training and testing have more diverse tools and, in general, kinds of wires. Are you starting to have a discipline in managing the training data? Can they be reused for the three architectures?" ([UR-49](../UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data))

This page: what was removed because it was written by hand; the three ways of solving that are compared; the
dataset they all learn from; what was measured; and what it means. Code: `wirevm/model.py`,
`wirevm/datasets.py`, `experiments/e8_architectures/run.py`. Results: `experiments/e8_architectures/results-seed1.json`,
`results-seed2.json`.

## 1. What was removed

| What | What it was | Where it went |
| --- | --- | --- |
| The hints of the first model (M0) | a list, written by hand, of what to look at in a problem: the unit a number counts, the verb of its sentence, its role, which of two numbers is larger, whether a number was already used, and more. The model learned how much each hint mattered, but not which hints exist | `experiments/baseline_m0/policy_m0.py`, only to reproduce experiments E1 to E7. The machine's model is now `wirevm/model.py`, which knows no key and no wire type |
| The checks of the thinking loop | rules written by hand about what a good answer looks like ("a count must be whole", "the answer must count what the question asks") | `experiments/baseline_m0/checks_m0.py`, only for E5. No check is registered by default; only a constraint said in the session and kept in force (`vm.bound`) still judges an answer |
| The reading rule for family sentences | a rule that turned one sentence shape ("Ana is the mother of Dan") into a parent fact | `experiments/e4_engine/reading.sop`, only for E4. Family facts now come as wires; the rules that remain in `worlds/kin/rules.sop` are knowledge ("a grandparent is a parent's parent") |

What stays, and why: reading digits into numbers (`wirevm/tools/perceive.py`) is like a calculator reading its
keys, it decides nothing; the contracts of the TWires say which calls are legal; the family rules are knowledge
of the domain, as in a book.

`tests/test_architecture.py` fails if the model, or any part of the machine's core, names a key or a wire type,
or if a check is registered.

## 2. The three architectures

| Name | What it does | Model |
| --- | --- | --- |
| **Search** | chooses the next call; tries the few likeliest calls on copies of the machine; the runs that reach an answer vote with their probabilities. It can go back and try another call | the same as Step |
| **Step** | chooses the next call; the machine executes it; never goes back | the model looks at the current state |
| **Plan** | decides every call from the problem as read, before any result is seen; the machine executes the plan | a model of the same size that looks at the initial state and the step number |

Search and Step share one trained model, so going back is the only difference between them. Step and Plan
differ only in what the model looks at. All three choose only among the calls the contracts allow at that
moment.

## 3. The shared dataset

`python3 -m wirevm.datasets build` writes `datasets/mix-v1.jsonl.gz` (2,837 rows, 160 KB) and its manifest
`datasets/mix-v1.json` (counts, the reader, a SHA-256 of the file). It is built once; every architecture reads
the same file, and `wirevm.datasets.load` refuses a file that does not match its manifest. Each row has the
text, the circuit the machine loads, the answer, and the sequence of calls that solves it, **verified by running
it**; a row whose calls do not reproduce the answer is not written (none was dropped).

| Kind | What | Tools | Train | Test | Held out |
| --- | --- | --- | ---: | ---: | --- |
| arithmetic | word problems, one to three operations | add, sub, mul, div, halt | 387 | 207 | the family `mul_sub` (100) |
| lookup | word problems that need a dozen, a week, a pair from the knowledge base | the same, kb-find | 213 | 93 | — |
| remainder | "how many are left over", with contrasts that must not use it | rem | 295 | 146 | other words (148); a way of asking never trained on (150) |
| comparison | "how many does the one with more have", with contrasts | max | 300 | 150 | other words (148); a way of asking never trained on (150) |
| deduction | parent facts given as wires; "who is the grandparent / sibling of …?" read from text | deduce (the rule engine), halt | 200 | 100 | the relation `uncle` (50) |

The same rows train all three: Search and Step learn each step of a sequence, Plan learns the whole sequence
from the problem as read.

## 4. What was measured

*Measured* (`experiments/e8_architectures/run.py --seed 1|2`), problems solved, seed 1 / seed 2. The model is
the same size for all (1,024 components, one hidden layer of 128 units), trained 10 passes on the 1,395
training rows (3,463 steps).

| Kind / part | Rows | Search | Step | Plan |
| --- | ---: | ---: | ---: | ---: |
| arithmetic / test | 207 | 96.6 / 99.5 | 96.1 / 99.5 | 99.0 / 98.1 |
| lookup / test | 93 | 98.9 / 98.9 | 98.9 / 98.9 | 100.0 / 98.9 |
| remainder / test | 146 | 97.9 / 98.6 | 97.9 / 98.6 | 99.3 / 99.3 |
| comparison / test | 150 | 98.7 / 100.0 | 98.7 / 100.0 | 100.0 / 99.3 |
| deduction / test | 100 | 99.0 / 100.0 | 99.0 / 100.0 | 98.0 / 100.0 |
| remainder / other words | 148 | 89.2 / 89.9 | 89.2 / 89.9 | 87.8 / 90.5 |
| comparison / other words | 148 | 92.6 / 91.9 | 92.6 / 91.9 | 98.0 / 95.3 |
| remainder / a way of asking never trained on | 150 | 23.3 / 29.3 | 24.0 / 29.3 | 64.0 / 34.7 |
| comparison / a way of asking never trained on | 150 | 28.7 / 40.0 | 28.7 / 40.0 | 44.0 / 56.0 |
| arithmetic / a family never trained on (`mul_sub`) | 100 | 22.0 / 50.0 | 23.0 / 53.0 | 1.0 / 1.0 |
| deduction / a relation never trained on (`uncle`) | 50 | 0 / 0 | 0 / 0 | 4.0 / 2.0 |

Time per problem: Search 35 to 38 ms, Step 17 ms, Plan 18 ms. Each run takes about six minutes on one core.

## 5. What it shows

- **Without any hand-written rule, all three learn every kind of task they were trained on**: 96% to 100% on new
  problems of the trained families, for numbers, lookups, remainders, comparisons and deductions alike.
- **Going back adds nothing here.** Search solves the same as Step and takes twice as long. With no check to
  reject a wrong answer, the vote among variants follows the model's own probabilities, which already chose the
  first variant. Going back can only help if something other than the model can say an answer is wrong: a
  check, a second derivation, a constraint in force. That is the role the removed checks played (E5 measured +2
  to +8 points with them).
- **Deciding the whole plan from the problem is as good as deciding step by step on these short problems**, and
  better on a way of asking never trained on (35% to 64% against 24% to 40%). It is much worse on a family of
  arithmetic never trained on (1% against 23% to 53%): when the order of operations is new, looking at the
  results as they appear helps.
- **What none of them does: transfer to what was never seen.** A new way of asking is solved 24% to 64%, a new
  combination of operations at most 53%, a new family relation 0% to 4%. The relation case has a simple cause:
  the model sees the word "uncle" in the question and the type `kin.uncle` of the derived fact as unrelated
  symbols, so it cannot know which derived fact answers.
- **Seeds disagree by up to 30 points on the held-out parts** (arithmetic family 22% / 50%; remainder wording
  64% / 35%). Two seeds rank the architectures on the trained parts; on the held-out parts they show the range.

## 6. Next

| # | Run | Why |
| --- | --- | --- |
| 1 | Identifiers seen as words: a type `kin.uncle` and a key `count_about` also give the symbols of their parts (`kin`, `uncle`) | a generic change (how strings are cut), not a rule; it should let the word in the question meet the type of the fact |
| 2 | More ways of asking in the training data, from real problems with their numbers and names replaced by slots (the GSM8K questions whose steps are known) | the measured limit is ways of asking, not examples |
| 3 | A check that is not written by hand: a second derivation by another route, or the answer recomputed on the twin problems | gives Search something to go back on |
| 4 | Composed problems of 8 to 16 steps | where Plan and Step should part |
| 5 | Five seeds instead of two on the held-out parts | the range is wide |
