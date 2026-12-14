[Specifications](../README.md) › DS31 VSA points

# Wires as VSA points, and the next call as the nearest legal point

> **DS31.** An experiment, built and measured (E7); its model is now the machine's model.
> **Requirements:** [UR-48](../UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire), [UR-46](../UR.md#ur-46-all-the-processing-code-stays-in-tools-nothing-hardcoded), [UR-49](../UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data), [UR-19](../UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating), [UR-50](../UR.md#ur-50-text-out-as-a-pure-llm-syntax-wires-in-syntax-wires-out-beside-the-tool-wires), [UR-51](../UR.md#ur-51-a-small-assistant-general-simple-talk-from-a-base-model-the-domain-from-tools-in-a-browser), [UR-52](../UR.md#ur-52-language-first-then-tools-on-the-same-model-a-25m-model-estimates-per-strategy), [UR-53](../UR.md#ur-53-where-a-word-gets-its-meaning-keeping-fluency-when-fine-tuning-on-tools) · **Functions:** [FS-23](../FS.md#fs-23-the-next-call-as-the-nearest-legal-vsa-point), [FS-25](../FS.md#fs-25-three-architectures-search-step-plan), [FS-27](../FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) · **Qualities:** [NFS-16](../NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code)

## Abstract: the request, in the owner's words

> "Our wires and even our circuits can easily be translated into VSA points. We could simplify the whole system and do everything as the prediction of the next VSA point. The syntactic analysis helps us. We generate tool-call plans with LLMs; the plans are then turned into VSA points. Do we have any chance to learn how this passage is made, that is next wire or next circuit plan and that is all, so as to simplify the architecture? We should perhaps try this as the first experiment; the other architecture seems to me to have become rather complex." ([UR-48](../UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment))

This page: the proposal to reduce the machine's model to one operation, predicting the next point of a
vector-symbolic space; the generic encoder that turns any wire into a point; the three decoders tried; what
was measured against the baseline model M0 on the same problems; what this would simplify and what it would
not; and what to run next. Code: `experiments/e7_vsa/run.py`; results `experiments/e7_vsa/results-seed1.json`,
`results-seed2.json`.


> **Since 2026-12-14.** The generic model of this page is now the machine's model (`wirevm/model.py`), and the
> comparison of the three ways of using it, on a dataset with five kinds of task, is
> [Three architectures](DS32-three-architectures.md). This page keeps the first experiment, on the micro-world,
> against M0.

## 1. The proposal

Wires and circuits translate naturally into points of a VSA space (a vector-symbolic architecture: symbols are
random high-dimensional vectors, a pair key–value is their product component by component, a set is their sum).
If a step of the machine is "choose the next wire", the whole model can be "predict the next point". Plans of
tool calls can come from anywhere, including language models, once they are turned into points. The question
is whether the passage from a problem to its next call, or to its whole plan, can be learned that way, so that
the architecture becomes simpler.

## 2. The encoder: generic over wire types and keys

| Element | Point |
| --- | --- |
| a symbol: a type, a key, a string value | a random vector of ±1 in D components, fixed by a hash of the symbol |
| a number written in digits | the symbol `#number` plus a level code of its magnitude (log10): neighbouring magnitudes share most components, so the model can compare sizes without learning any value |
| a wire | its type, plus every key bound to its value; a reference is the point of the wire referred to, one level less deep (three levels for a parameter); the wires that refer to it, bound to the inverse of their key; its position in memory, as a level code |
| the state S | the sum of every wire the machine holds: working memory and the calls made so far |
| a call C | the TWire's symbol; each parameter's key bound to the TWire and to the point of the wire it passes; the two parameters bound together |

Every vector is scaled to the norm of a symbol, so a nested wire weighs as much as a symbol. (Without this, the
first runs gave 16% to 50%: nested wires were drowned and most candidate calls had the same point.)

The encoder names no wire type and no key. It knows three things about data: strings, references, and numbers
written in digits. It satisfies the rule of generic code ([NFS-16](../NFS.md)) that M0's hand-made features break
([DS30](DS30-core-and-tools.md#6-what-still-departs-from-the-rules)).

## 3. The decoders

In all three, the answer is chosen **among the calls the contracts allow at that moment** (the machine's menu):
the predicted point is decoded to the nearest legal call, never to a free point.

| Decoder | Predicts | From |
| --- | --- | --- |
| `vsa-linear` | a point P = a + b·S; the call whose point is nearest to P | the current state |
| `vsa-next` | a score for each legal call, by a small network: one hidden layer of 128 units over the call point and its product with the state point | the current state |
| `vsa-plan` | the same network, but from the **initial** state bound to the step's position: the whole plan is decided from the problem as read, without looking at what the calls produced; only the menu changes as results appear | the initial state and the step number |

All are trained on the steps of verified traces, softmax over the menu, on a CPU. D = 1,024.

## 4. What was measured

*Measured* (`experiments/e7_vsa/run.py --seed 1|2 --hidden 128 --epochs 10`), the micro-world of E1: the same
600 training problems, the same 400 unseen ones, the same circuits read by soplang-nlu, the same verified
traces. Unseen problems solved, seed 1 / seed 2:

| Model | Trained on reference traces | Trained on traces found from steps and a twin |
| --- | ---: | ---: |
| M0 (hand-made features) | 99.5% / 99.5% | 99.5% / 99.8% |
| `vsa-linear` | 95.8% / 98.2% | 96.2% / 98.0% |
| `vsa-next` | 98.5% / 99.8% | 93.5% / 99.8% |
| `vsa-plan` (the whole plan from the problem as read) | 99.8% / 100.0% | 98.5% / 99.5% |

A family left out of training, then tested (reference traces):

| Family left out | M0 | `vsa-linear` | `vsa-next` | `vsa-plan` |
| --- | ---: | ---: | ---: | ---: |
| `mul_sub` | 70.8% / 84.6% | 12.5% / 30.8% | 20.8% / 50.0% | 0% / 0% |
| `dozen_sub` | 92.9% / 93.3% | 0% / 0% | 7.1% / 0% | 0% / 0% |
| `sub_mul` | 0% / 0% | 0% / 0% | 0% / 0% | 13.9% / 3.6% |
| `add_div` | 0% / 0% | 0% / 0% | 0% / 0% | 4.5% / 0% |
| `two_mul_add` | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% |

Time: 20 to 38 ms per problem for the VSA models (encoding in numpy, every wire every step); about 1,100 s
per seed for the whole experiment, 17 trainings.

## 5. What it shows

- **Inside the trained kinds of problem, the generic encoder is as good as the hand-made one.** A model that
  knows no wire type and no key solves 98.5% to 100% with a small network (`vsa-plan`), against 99.5% to 99.8%
  for M0. The hand-made features of M0 are not needed for this.
- **The whole plan can be decided from the problem as read.** `vsa-plan` looks at the initial state only, and
  is as good as deciding step by step on these problems of one to four steps. Long problems are not tested.
- **It transfers less.** Where M0 carries a known step into a new combination (`mul_sub` 71% to 85%,
  `dozen_sub` 93%), the VSA models mostly do not (0% to 50%). M0's features were written to generalise across
  families ("the result of the last call", "the number whose unit the question asks"); the generic encoder
  sees whole wires, and a new combination looks new. Few-shot examples should close this as for M0 (E1b), not
  measured yet.
- **Small networks are not stable here**: `vsa-next` fell to 8% on one family with one seed and one kind of
  trace (two_mul_add, steps and a twin), while the other seed solved it. Two seeds are not enough to rank
  `vsa-next` against `vsa-plan`.

## 6. What it would simplify, and what it would not

| Part | With VSA points |
| --- | --- |
| The model's encoder (M0's features, which name keys of the syntax schema) | **replaced** by the generic encoder: no hand-made feature, no key name; the one departure from the rule of generic code goes away |
| The model | one small network over points, the same for every TWire and every kind of wire, including meaning wires and wires of new tools |
| Plans from other sources (a language model, a planner, a person) | turned into points by the same encoder; usable as training data after they pass the same verification by execution |
| The menu of legal calls and the contracts | **kept**: decoding to the nearest legal call is what keeps a prediction executable |
| Execution, verification of traces, twins | **kept**: they make the training data; without them a plan's label is unchecked |
| Thinking (variants, checks, vote) | kept; a point model gives scores the same way |

So the simplification is real but bounded: one generic model instead of a hand-made encoder, inside the same
machine. "Next point and nothing else" would drop the menu and the verification, and with them the guarantees
the experiments rest on.

## 7. Next

| # | Run | Decides |
| --- | --- | --- |
| 1 | E1b with the VSA models: 0, 2, 5, 10, 20 examples of a left-out family | whether a few examples close the transfer gap, as for M0 |
| 2 | E6 with the VSA model: teach a new TWire; held-out wording | whether a generic encoder changes the wording limit (random word symbols should not; word vectors in the symbols should) |
| 3 | Composed problems of 8 to 16 steps: `vsa-plan` against `vsa-next` | whether deciding from the problem alone holds when results matter |
| 4 | Plans written by a language model for GSM8K questions, verified by execution, turned into points | whether such plans train the model as well as discovered traces |
| 5 | If 1 to 3 hold: the VSA model as the default in `wirevm/policy.py`, M0 kept as the baseline | the architecture |
