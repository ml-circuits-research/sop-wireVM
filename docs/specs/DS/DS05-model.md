[Specifications](../README.md) › DS05 The model

# The next-TWire model

> **DS05.** Explains M0, now archived; the machine uses the generic model (DS32).
> **Requirements:** [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire), [UR-16](../UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm), [UR-17](../UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm), [UR-07](../UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-48](../UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-46](../UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded) · **Functions:** [FS-04](../FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire), [FS-07](../FS.md#fs-07-training-the-model-on-verified-steps), [FS-23](../FS.md#fs-23-the-next-call-as-the-nearest-legal-vsa-point) · **Qualities:** [NFS-03](../NFS.md#nfs-03-a-small-fast-efficient-model-no-llm-at-run-time), [NFS-16](../NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code)

## Abstract: the request, in the owner's words

> "A model predicts the next TWire; the machine executes it, and this repeats until a termination TWire." ([UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire))

> "Do you see a kind of LLM that can be made this way: small, fast, efficient, to solve known problems? Must our student be an LLM? Can it not be something smaller? Is this what you say is the most feasible?" ([UR-16](../UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm))

> **About the model on this page.** This page explains M0, the first model, which looked at a list of hints written by hand. M0 is no longer part of the machine: it is kept in `experiments/baseline_m0/policy_m0.py` only to reproduce experiments E1 to E7. The machine's model is now `wirevm/model.py`, which looks at whole wires as vectors and knows no key or wire type ([Three architectures](DS32-three-architectures.md)). What this page says about the machine, the list of legal calls and training on verified steps still holds; what it says about features and hints describes M0.

This page: what the model must do, the baseline that exists, and what to train on the DGX Spark.
Code: `experiments/baseline_m0/policy_m0.py`. A step-by-step account for programmers: [How training works](DS12-training.md),
[How solving works](../../../archive/docs/specs/DS/DS13-solving.md).

## The task

At each step the model gets working memory and returns one call, or abstains.

```text
candidates(vm)   the calls the machine would accept, from the typed signatures     (the mask; no learning)
score            one number per candidate                                           (the model)
choose           the best candidate; none if its probability is below a threshold   (abstention)
```

The model never generates text. It ranks a finite list: a TWire and one WMem wire per parameter. This is the
interface every model below keeps, so models can be exchanged without touching the machine or the traces.

## How the parameters of a call are chosen

They are chosen, not generated. The machine lists every call it would accept, each TWire with each fitting
combination of wires; the model gives every call a score; the best one is executed. An unseen problem, as
`experiments/e1_toy/show_choice.py` prints it:

> Ben has 8 shelves. There are 13 stickers in each shelf. Ben gives 56 stickers to Sam. How many stickers does
> Ben have left?

| Step | Valid calls | The model's choice | Probability |
| --- | ---: | --- | ---: |
| 1 | 31 | `tool.mul a=$q1 b=$q2` (8 shelves, 13 stickers) → 104 | 99.2% |
| 2 | 50 | `tool.sub a=$r1 b=$q3` (104, 56 stickers) → 48 | 99.5% |
| 3 | 75 | `tool.halt answer=$r2` | 99.9% |

The 31 calls of step 1 are 3 additions, 6 subtractions, 3 multiplications, 6 divisions, 3 halts and 10 lookups
(one per nominal of the circuit). The list grows with the wires (31, 50, 75). With hundreds of TWires the choice should be made in two stages,
the TWire first and then each parameter, so that the numbers of variants add instead of multiplying. That is
not built.

A value that is not a wire cannot be a parameter. A constant, a relation or a fact that the text does not hold
is brought first, by a lookup or an engine.

Which TWires the model may use is a setting, not code: `Featurizer(ops=…, extra=('tool.deduce',), facts=True)`
takes any registered TWire with two number parameters (`ops`) or with one parameter that refers to a nominal
(`extra`), and lets `tool.halt` answer with a fact.

## M0: the baseline that exists

A linear ranker over hashed symbolic features (2^18 weights), trained by softmax regression in seconds on a
CPU. A number wire is described by the words around it in the circuit: the head it counts, the verb of its
clause, its role, the markers and neighbours; plus the question's words, the step number, and a few relations
between the two operands (same head, same sentence, which is larger). No feature names a problem.

*Measured* (E1, trained on reference traces of 599 problems, 400 unseen problems of the same 13 families, circuits
read by soplang-nlu):

| Measure | Value |
| --- | --- |
| Unseen problems solved, the model alone in the loop | 99.5% |
| With abstention below probability 0.5 | answers 93.8%, of which right 99.5% |
| A family left out of training | `dozen_sub` 93%, `mul_sub` 71%; `sub_mul`, `add_div`, `two_mul_add` 0% |
| Circuits damaged in half of the sentences (a lost or wrong attachment, subject and complement exchanged) | 99.0% |

What this shows and what it does not:

- The interface works and the loop closes: a model trained only on discovered traces solves new problems.
- **It does not compose from nothing, and it needs little.** A combination of steps never seen in training is
  solved only when it is close to a seen one. But a few solved examples are enough (*measured*, E1b, seed 1 /
  seed 2):

  | New family | 0 examples | 2 | 5 | 10 | 20 |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | `add_div` | 0% / 0% | 11% / 11% | 100% / 100% | 100% / 100% | 100% / 100% |
  | `two_mul_add` | 0% / 0% | 32% / 30% | 96% / 100% | 100% / 100% | 100% / 100% |
  | `sub_mul` | 0% / 0% | 14% / 14% | 67% / 71% | 89% / 100% | 100% / 100% |

  Discovery does not have this limit: the search finds the trace of a new combination as soon as a problem of
  that kind comes with a solution. What is missing at zero examples is only the model's first choice. Where
  an engine does the chaining, no example is needed at all ([Engines](DS09-engines.md)).
- The damage test is weak evidence: the micro-world is simple and words are never lost. It says that wrong
  structure alone does not break the loop here; it says nothing yet about real readings of real text.

## Which student

The model ranks calls; it does not write text. So it need not be a generative language model. What it needs
is knowledge of words: M0 knows only the words of its training problems, and an unseen word has weight zero.
That knowledge can sit in three places: in pretrained weights, in word vectors given as input, or in the KB
(synonyms and kinds brought as wires). The smaller the model, the more must sit in the KB and the more
examples each class needs.

| Student | Size | Knowledge of words | State |
| --- | --- | --- | --- |
| M0, linear | 0.26 million weights | the training words only | built, measured. Its encoder is hand-made: it names keys of the syntax schema and relations between numbers ([Core and tools](DS30-core-and-tools.md#6-what-still-departs-from-the-rules)) |
| A generic encoder: wires as VSA points | a small network, about 260,000 weights at D = 1,024 | the training words only | built as an experiment ([DS31](DS31-vsa-points.md)): 98.5% to 100% inside trained kinds, weaker transfer |
| M1, a transformer over wires, from scratch | 5 to 30 million | the training words only | not built |
| M1 with word vectors or a small pretrained encoder | tens of millions | synonyms, related words | not built |
| M2, a small language model | 270 million to 1 billion | the most, with some common sense | not built |

The third line is the first to try for "small, fast, known problems": it is of the size of soplang-nlu's own
readers and runs on a CPU. The rule for choosing: train all four on the same traces and keep the smallest that
passes gate G3. The test that separates them uses problems worded with words unseen in training.

**A large model as teacher, never as solver.** For a new TWire or a new class, a large language model can write
problems, steps and twins; the machine executes them and keeps only the traces that verify, so the teacher may
be wrong without harm. The student is then trained on verified traces. Small models specialised for tool calls
exist in this form: Google's [FunctionGemma](https://ai.google.dev/gemma/docs/functiongemma/model_card) is a
270-million-weight model meant to be fine-tuned per task, and its
[tuning guide](https://developers.googleblog.com/en/a-guide-to-fine-tuning-functiongemma/) names distillation
from a large model through synthetic data. Their known weakness is several steps in a row: a
[study of models under 3 billion weights](https://arxiv.org/abs/2511.22138) reports about 56% at best on
multi-turn tasks, and [another](https://arxiv.org/abs/2603.06713) names tool definitions that fill the context
and errors that add up across steps. This design removes those causes by construction (the model picks among
valid calls and existing wires; the state is wires, not a growing transcript; each step is executed and
checked), which is an argument, not a measurement.

## What to train on the DGX Spark

| Model | What it is | Why |
| --- | --- | --- |
| **M1, wire transformer** | Each WMem wire becomes a vector (type, keys, word embeddings of its values, number features, the wires it refers to as attention bias). A few layers of attention over the wires. A candidate is scored from the vectors of its TWire and its argument wires. 5 to 30 million weights, trained from scratch on (WMem, candidates, chosen) examples. | The intended model: small, fast (thousands of steps per second), reads wires not text. Tests whether learned features beat M0's hand-made ones and whether composition improves. |
| **M2, pretrained encoder** | The same scoring head on top of a small pretrained language model that reads the wires as text (adapter weights only). | An upper bound on what word knowledge buys. If M2 is far above M1, the gap is lexical: put word vectors or KB wires into M1 rather than making M1 larger. |
| **Baseline without the machine** | The same pretrained model fine-tuned to output the answer directly. | Shows what the machine adds: exact arithmetic, a checkable trace, abstention. If it wins clearly on a class, that class does not need the machine. |

Training recipe for M1 and M2: imitation of the discovered traces (cross-entropy over the candidates of each
step), early stopping on held-out problems solved in the loop, not on step accuracy; then refinement rounds
([Self-learning](DS04-self-learning.md#refinement)). Evaluation is always closed-loop.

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
