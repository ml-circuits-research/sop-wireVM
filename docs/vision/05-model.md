[Vision](README.md) › The model

# The next-TWire model

This page: what the model must do, the baseline that exists, and what to train on the DGX Spark.
Code: `wirevm/policy.py`.

## The task

At each step the model gets working memory and returns one call, or abstains.

```text
candidates(vm)   the calls the machine would accept, from the typed signatures     (the mask; no learning)
score            one number per candidate                                           (the model)
choose           the best candidate; none if its probability is below a threshold   (abstention)
```

The model never generates text. It ranks a finite list: a TWire and one WMem wire per parameter. This is the
interface every model below keeps, so models can be exchanged without touching the machine or the traces.

## M0: the baseline that exists

A linear ranker over hashed symbolic features (2^18 weights), trained by softmax regression in seconds on a
CPU. A number wire is described by the words around it in the circuit: the head it counts, the verb of its
clause, its role, the markers and neighbours; plus the question's words, the step number, and a few relations
between the two operands (same head, same sentence, which is larger). No feature names a problem.

*Measured* (E1, trained on reference traces of 599 problems, 400 unseen problems of the same 13 families):

| Measure | Value |
| --- | --- |
| Unseen problems solved, the model alone in the loop | 99.8% |
| With abstention below probability 0.5 | answers 93.8%, of which right 99.7% |
| A family left out of training | `dozen_sub` 82%, `mul_sub` 63%; `sub_mul`, `add_div`, `two_mul_add` 0 to 2% |
| Circuits damaged in half of the sentences (a lost or wrong attachment, subject and complement exchanged) | 99.5% |

What this shows and what it does not:

- The interface works and the loop closes: a model trained only on discovered traces solves new problems.
- **It does not compose.** A combination of steps never seen in training is solved only when it is close to a
  seen one. A better model may narrow this; the plan must not rely on it. Each problem class needs examples.
- The damage test is weak evidence: the micro-world is simple and words are never lost. It says that wrong
  structure alone does not break the loop here; it says nothing yet about real readings of real text.

## What to train on the DGX Spark

| Model | What it is | Why |
| --- | --- | --- |
| **M1, wire transformer** | Each WMem wire becomes a vector (type, keys, word embeddings of its values, number features, the wires it refers to as attention bias). A few layers of attention over the wires. A candidate is scored from the vectors of its TWire and its argument wires. 5 to 30 million weights, trained from scratch on (WMem, candidates, chosen) examples. | The intended model: small, fast (thousands of steps per second), reads wires not text. Tests whether learned features beat M0's hand-made ones and whether composition improves. |
| **M2, pretrained encoder** | The same scoring head on top of a small pretrained language model that reads the wires as text (adapter weights only). | An upper bound on what word knowledge buys. If M2 is far above M1, the gap is lexical: put word vectors or KB wires into M1 rather than making M1 larger. |
| **Baseline without the machine** | The same pretrained model fine-tuned to output the answer directly. | Shows what the machine adds: exact arithmetic, a checkable trace, abstention. If it wins clearly on a class, that class does not need the machine. |

Training recipe for M1 and M2: imitation of the discovered traces (cross-entropy over the candidates of each
step), early stopping on held-out problems solved in the loop, not on step accuracy; then refinement rounds
([Self-learning](04-self-learning.md#refinement)). Evaluation is always closed-loop.

The machine fits the hardware. The DGX Spark has a 20-core Arm CPU, 128 GB of memory shared by CPU and GPU, and
1 or 4 TB of storage ([NVIDIA hardware overview](https://docs.nvidia.com/dgx/dgx-spark/hardware.html)). Trace
discovery is CPU work that runs per problem in parallel; M1 trains in minutes to hours at these sizes; the
shared memory leaves room for a KB index beside the model. The system is Arm: check that each Python wheel and
each KB engine has an Arm build before planning around it.

## Measures to report, always together

| Measure | Why |
| --- | --- |
| Problems solved, closed loop, on held-out problems of trained classes | The claim of the project |
| The same on a class left out | How far it composes |
| Answered and right-among-answered at an abstention threshold | Whether "I do not know" is reliable |
| Traces that are the reference function (where known) | Whether it is right for the right reason |
| Steps per problem, milliseconds per step | Cost |
