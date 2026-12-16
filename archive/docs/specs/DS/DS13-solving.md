[Specifications](../README.md) › DS13 How solving works

# How solving works, for programmers

> **DS13.** Explains solving with M0, now archived; the loop is the same for the generic model.
> **Requirements:** [UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire), [UR-17](../UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm) · **Functions:** [FS-04](../FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire) · **Qualities:** [NFS-12](../NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model)

## Abstract: the request, in the owner's words

> "Is the training and the operation explained well? The audience is programmers, not ML researchers. Write these things in separate pages, and explain them to me too. Is it a kind of SOP Lang modality, or how?" ([UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers))

> **About the model on this page.** This page explains M0, the first model, which looked at a list of hints written by hand. M0 is no longer part of the machine: it is kept in `experiments/baseline_m0/policy_m0.py` only to reproduce experiments E1 to E7. The machine's model is now `wirevm/model.py`, which looks at whole wires as vectors and knows no key or wire type ([Three architectures](DS32-three-architectures.md)). What this page says about the machine, the list of legal calls and training on verified steps still holds; what it says about features and hints describes M0.

This page: what goes in when the trained system solves a new problem, how the model is asked at every step,
what the model decides and what it does not, and what comes out. The listing is output of
`python3 experiments/e1_toy/walkthrough.py` (seed 1); the code is `wirevm/vm.py`, `experiments/baseline_m0/policy_m0.py` and the tools in `wirevm/tools/`.

## In one paragraph

Solving is a loop. The machine holds the problem as wires. At every step it lists the calls it would accept,
the model gives each one a score, the best one is executed by ordinary code, and its result becomes new wires.
The loop ends when the model chooses `tool.halt`. The model is asked once per step and does nothing else: it
reads no text, writes no text, computes no number, and cannot name a call the machine would refuse.

## What goes in

| Input | Where it comes from |
| --- | --- |
| The text of the problem | the user |
| Its circuit | soplang-nlu's reader, as for training |
| The model file | `Policy.load('model.npz')` |
| The registered TWires | `wirevm/twires.py` and the tool modules that are loaded; must include those named in the model file's settings |
| A KB, a session context | optional; what `tool.kb-find`, `tool.ctx-find` and engines read |

No answer, no steps, no twin: those are training inputs only.

## The loop, with one unseen problem

> Ben has 8 shelves. There are 13 stickers in each shelf. Ben gives 56 stickers to Sam. How many stickers does
> Ben have left?

```python
vm = VM(kb=kb)
vm.load(circuit)                           # wires of the text + q1 = 8 shelves, q2 = 13 stickers, q3 = 56 stickers
policy = Policy.load('model.npz')
answer = policy.solve(vm)                  # the loop below
```

Inside `solve`, at every step:

```python
calls, M = policy.f.featurize(vm)          # 1. every call the machine would accept, and its features (integers)
scores   = policy.w[M].sum(axis=1)         # 2. one score per call: the sum of its features' weights
p        = softmax(scores)                 # 3. scores as probabilities
best     = p.argmax()                      # 4. the most likely call (or none, if p[best] < a threshold)
vm.step(vm.call(*calls[best]))             # 5. the machine executes it; the model is not involved
```

What happened, step by step:

| Step | Candidates | Best three (score, probability) | Executed |
| ---: | ---: | --- | --- |
| 1 | 31 | `tool.mul a=$q1 b=$q2` 8.76, 99.2% · `tool.mul a=$q1 b=$q3` 3.09, 0.3% · `tool.sub a=$q1 b=$q3` 1.36, 0.1% | `@r1 vm.num value=104 by=$t1` |
| 2 | 50 | `tool.sub a=$r1 b=$q3` 11.46, 99.5% · `tool.mul a=$q2 b=$r1` 5.85, 0.4% · `tool.mul a=$q3 b=$r1` 3.69, 0.0% | `@r2 vm.num value=48 by=$t2` |
| 3 | 75 | `tool.halt answer=$r2` 15.99, 99.9% · `tool.add a=$r1 b=$r2` 8.43 · `tool.sub a=$r1 b=$r2` 8.11 | the run ends; answer 48 |

Two things to notice. The multiplication 8 × 13 = 104 is done by the code of `tool.mul`, not by the model; the
model only chose it. And the list grows (30, 49, 74) because each result is a new wire that can be a parameter.

How a row of scores turns back into a call with wire ids, step by step:
[The model in SOP terms](DS15-model-in-sop-terms.md#7-step-f-from-the-row-back-to-a-wire).

## Who decides what

| Decision | Made by |
| --- | --- |
| Which number words become number wires | the machine, by a fixed rule, at load |
| Which calls are possible at this step | the machine, from the TWires' typed parameters (`VM.check`) |
| **Which of those calls to make** | **the model** |
| What a call computes or brings | the TWire's code, an engine, the KB |
| Whether the run is over | the model (by choosing `tool.halt`), or the step limit |
| Whether to answer at all | a threshold on the model's probability, or thinking's support |

## What comes out

```sop
@t1 tool.mul a=$q1 b=$q2          @r1 vm.num value=104 by=$t1
@t2 tool.sub a=$r1 b=$q3          @r2 vm.num value=48 by=$t2
@t3 tool.halt answer=$r2
```

- **The answer**: 48 (a number, a word, or a fact wire).
- **The trace**: the calls, as SOP wires. Each derived wire names the call that made it (`by=$t1`), each call
  names its parameters, each parameter goes back to a word of the text, the KB or an engine's proof.
  `vm.support('r2')` returns the whole chain. This is what makes a step explainable and checkable.
- Optionally, the probability of each chosen call: a low one marks the step to look at.

## Variants of the loop

| Variant | What changes | Cost on the micro-world |
| --- | --- | --- |
| First choice (`Policy.solve`) | as above | about 3 ms per problem |
| With abstention (`abstain_below=0.5`) | the run stops, with no answer, when the best call is not likely enough | the same |
| Thinking (`think.think`) | the best few calls are tried on copies of the machine, finished runs are checked and vote ([Thinking](DS10-thinking.md)) | 4 to 14 ms per problem |

All three use the same model file and the same `featurize`; only the loop around them differs.

## When it fails, and how that shows

| Failure | Visible as |
| --- | --- |
| A word the model never saw | its features have no weight; scores rest on the other features; often a lower probability |
| A kind of problem it never saw | a confident wrong choice is possible ([E1b](../../../experiments/README.md#e1b-how-many-examples-a-new-combination-needs)); thinking's checks or a twin catch some |
| The needed value is not in working memory | no candidate can produce the answer; the run halts wrong or reaches the step limit |
| A TWire the model was not trained with | it is offered only if the model's settings name it (`Featurizer(ops=…, extra=…)`); then it has no weights and is rarely chosen. A new TWire needs examples and a new fit. |

Each wrong answer comes with its trace, so the step where it went wrong can be read off directly.
