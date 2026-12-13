[Specifications](../README.md) › DS04 Self-learning

# Self-learning: from problems and solutions to a trained model

> **DS04.** Built and measured (E1, E2).
> **Requirements:** [UR-07](../UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-12](../UR.md#ur-12-no-blind-search) · **Functions:** [FS-06](../FS.md#fs-06-finding-the-twire-steps-of-a-solved-problem) · **Qualities:** [NFS-04](../NFS.md#nfs-04-training-data-of-quality-cheap-and-fast-on-cpu)

## Abstract: the request, in the owner's words

> "Self-learning: given (problem, solution), find the TWire steps, then train a model." ([UR-07](../UR.md#ur-07-self-learning-from-problems-and-solutions))

> "No blind search: typed arguments, deduplication of equivalent results, anti-shortcut checks, bootstrap." ([UR-12](../UR.md#ur-12-no-blind-search))

This page: how the system finds the TWire calls that lead to a solution, how it avoids traces that reach the
answer by chance, and how the model is trained on what was found. Code: `wirevm/search.py`,
`experiments/e1_toy/run.py`.

## The loop

```text
for each problem with a solution:
    discover   candidate traces that reach the solution          (search, not blind)
    verify     keep the trace that the solution supports         (anti-shortcut)
    compile    the trace as calls in a fixed order, replay it on the machine
train          the next-TWire model on (working memory, next call) pairs
refine         let the trained model choose among candidate traces of unsolved or doubtful problems; train again
evaluate       the model alone solves held-out problems, call by call, on the machine
```

## Discovery is not blind

A forward random search over calls grows with (TWires × wires²) per step. Four things keep it small; all are
in `discover()`.

| Technique | What it does |
| --- | --- |
| **Typed arguments** | Only wires that carry a number are arguments of a computing TWire. The registry says which TWires compute (`pure`). |
| **Bottom-up by size, equal functions kept once** | Expressions are built from the problem's numbers by number of operations. Each carries a *fingerprint*: the same expression evaluated in the field Z_p (p = 2^61 − 1) on random stand-ins for the problem's numbers. Two expressions with one fingerprint are the same function of the numbers, whatever their shape (a·b + a·c and a·(b + c)), and only the first is kept. |
| **Meet in the middle** | The last operation is not enumerated. For each left operand the needed right operand is solved for (`solve`) and looked up by value. |
| **The KB as a few leaves** | The numbers a tolerant lookup returns for the problem's own nominals join the leaves, each at the cost of one `tool.kb-find` step. The search never walks the KB. |

*Measured* (E1): all traces of up to three operations for 600 micro-world problems, with KB leaves, in 3.5
seconds of Python on one core. *Measured* (E2, the C version): the whole analysis of GSM8K train, which
includes all functionally distinct traces of up to four operations for 1,779 problems and 37,859 searches for
single steps, runs in about 5 seconds.

For KB questions with several hops the same idea applies from both ends: expand from the wires of the question
and from the wire of the answer, each through bounded lookups, and join where they meet. Not built yet.

## Shortcuts: the central risk, measured

A trace can reach the right answer for the wrong reason. GSM8K's second problem: "$12 an hour … 50 minutes".
The reference is 12 / 60 × 50 = 10. But 60 − 50 = 10 too, and it is shorter.

*Measured* on GSM8K train (E2), for the 1,779 problems whose reference uses only numbers written in the question
and at most four operations (the easiest quarter):

| Operations in the reference | Problems | Distinct traces that reach the answer (median) | A smaller, different trace exists | The smallest trace is the reference |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 773 | 2 | 16.6% | 63.1% |
| 3 | 631 | 10 | 71.2% | 23.5% |
| 4 | 357 | 108 | 92.2% | 7.2% |
| all (1 to 4) | 1,779 | 4 | 50.9% | 38.0% |

"Different" means a different function of the question's numbers: it would give another answer if the numbers
changed. (Where the numbers of a question are themselves dependent, a different function can still be a
correct method; the count is an upper bound on true shortcuts.) A model trained on the smallest traces would
learn mostly shortcuts.

## What a solution can give, and what each is worth

| The solution gives | Mechanism | GSM8K (E2) | Micro-world (E1): traces right / unseen problems solved |
| --- | --- | --- | --- |
| The answer only | cheapest trace | smallest trace is the reference: 38% (easiest quarter) | 60% / 71% |
| The answer only, then refinement | the model re-ranks the traces that reach the answer, three rounds | — | 78% / 81% |
| The answer of a **twin** (same problem, other numbers) | keep only traces that also give the twin's answer | — | one twin: 95% / 93%; three twins: 100% / 93% |
| Its **intermediate values** | reach each value in turn | per step, the smallest trace is the reference: 71% | 74% / 88% |
| Its **steps** (operation and operand values) | only which wire holds a value stays open | whole trace determined, up to constants: 73% of problems; at most four candidates: 91% | 89% / 98% |
| Steps and one twin | the twin settles equal values | — | 99% / 99.5% |
| The reference program (upper bound) | — | — | 100% / 99.5% |

E1 figures are seed 1 (599 training problems, 400 unseen), on circuits read by soplang-nlu; seed 2 agrees within
a few points
([experiments](../../../experiments/README.md)). Three lessons:

1. **Ask for more than the answer.** GSM8K gives steps (`<<48/2=24>>`); MathQA gives operation programs; a
   generator or a template gives twins. Use datasets that have one of them.
2. **A twin is the anti-shortcut check.** A function that fits two independent instances by chance is rare.
   With small numbers one twin still lets about 5% through (measured: 2·x and x + x agree whenever the twin
   also draws 2); three twins left none. Draw twin numbers from a wide range.
3. **Right is not enough: traces must be consistent.** With three twins every trace is the right function,
   yet the model solves 93%, not 99.5%. The search keeps one arrangement per function, and not always the
   same one for the same kind of problem (x·(y/z) here, (x/z)·y there; a constant 12 fetched through "years"
   instead of "dozen"). Steps fix the arrangement, twins fix the function: together they reach the upper
   bound. Without steps, the arrangement should be chosen by the model (refinement inside one function).

## Compiling and replaying

`compile_trace` turns an expression into calls in a fixed order: the operand that appears earlier in WMem is
computed first, the operands of a commutative TWire are put in WMem order, a `tool.kb-find` comes just before the
first step that uses what it brings, `tool.halt` comes last. `replay` executes the calls on a fresh machine; a
trace is accepted only if the machine halts with the solution's answer. One problem, one sequence: the model
gets one target per step.

## Refinement

After the first training, the model itself helps discovery (expert iteration): for a problem with several
candidate traces it picks the most likely one; for a problem with none in the search budget it guides a beam
of calls. Measured so far only in the weakest setting (answer only): traces right 60% → 76%. It is the
mechanism that should carry the system beyond what exhaustive search reaches, and it is not yet tested there.

## Later: new TWires from traces

When the same sub-trace recurs in many solutions (multiply two numbers, then subtract a third), it can be
named and registered as a macro TWire. Traces get shorter and the search reaches further. This is how
complicated TWires can be learned instead of written. Not built.

## What the training set is

Every replayed step gives one example: the working memory before the step, the list of valid calls, and the
index of the call taken. E1: the reference traces of 599 problems give 1,744 examples. The examples do not depend on the model,
so they are written once and reused by every model ([The model](DS05-model.md)).
