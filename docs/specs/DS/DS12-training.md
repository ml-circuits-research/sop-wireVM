[Specifications](../README.md) › DS12 How training works

# How training works, for programmers

> **DS12.** Explains training with M0, now archived; the steps are the same for the generic model.
> **Requirements:** [UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers), [UR-07](../UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-16](../UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm) · **Functions:** [FS-07](../FS.md#fs-07-training-the-model-on-verified-steps) · **Qualities:** [NFS-12](../NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model)

## Abstract: the request, in the owner's words

> "Is the training and the operation explained well? The audience is programmers, not ML researchers. Write these things in separate pages, and explain them to me too. Is it a kind of SOP Lang modality, or how?" ([UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers))

> **About the model on this page.** This page explains M0, the first model, which looked at a list of hints written by hand. M0 is no longer part of the machine: it is kept in `experiments/baseline_m0/policy_m0.py` only to reproduce experiments E1 to E7. The machine's model is now `wirevm/model.py`, which looks at whole wires as vectors and knows no key or wire type ([Three architectures](DS32-three-architectures.md)). What this page says about the machine, the list of legal calls and training on verified steps still holds; what it says about features and hints describes M0.

This page: what goes into training, what comes out, and every step in between, on one real problem. No
machine-learning background is assumed. Every listing below is output of
`python3 experiments/e1_toy/walkthrough.py` (seed 1); the code is `wirevm/search.py` and `experiments/baseline_m0/policy_m0.py`.
Teaching the model one more TWire with the same steps, as commands: [Teaching a TWire](DS29-teaching-a-twire.md).

## In one paragraph

Training turns **problems with solutions** into **a table of numbers** (the model file). It has three stages.
*Discovery* finds, for each problem, the sequence of TWire calls that produces the known answer; this is a
search, no learning. *Example making* replays each sequence on the machine and writes down, at every step,
the list of calls that were possible and which one was taken. *Fitting* adjusts the table so that, for each
recorded step, the call that was taken gets the highest score. Only the third stage is "machine learning",
and its code is a dozen lines (`Policy.probabilities` and `Policy.fit`).

```text
problems + solutions ──discovery──▶ traces ──example making──▶ (step, candidate list, index taken) ──fitting──▶ model.npz
       (input)                      (SOP wires)                  (arrays of integers)                          (262,145 floats + vocabulary)
```

## What goes in

One record per problem:

| Field | Example | Required |
| --- | --- | --- |
| Text | `Eva has 3 shelves. There are 3 buttons in each shelf. Eva loses 4 buttons. How many buttons does Eva have left?` | yes |
| Circuit | the reader's SOP wires for the text (below) | yes; made from the text by soplang-nlu |
| Answer | `5` | yes |
| Steps of a worked solution | `3 × 3 = 9`, `9 − 4 = 5` | strongly advised ([why](DS04-self-learning.md#what-a-solution-can-give-and-what-each-is-worth)) |
| Twin problems | the same text with other numbers, and their answers | advised; settles ambiguities |

The circuit, as soplang-nlu reads it from the text and the machine receives it (the reader's own choices
included: "There" as a subject, "left" as a clause of its own):

```sop
@w1 syntax.nominal head="Eva"
@w2 syntax.clause form=declarative verb="has" subject=$w1 complement=$w3
@w3 syntax.nominal dependent="3" head="shelves"
@w4 syntax.nominal head="There"
@w5 syntax.clause form=declarative verb="are" subject=$w4 complement=$w6
@w6 syntax.nominal dependent="3" head="buttons"
@w7 syntax.relation marker="in" from=$w6 to=$w8
@w8 syntax.nominal dependent="each" head="shelf"
@w9 syntax.nominal head="Eva"
@w10 syntax.clause form=declarative verb="loses" subject=$w9 complement=$w11
@w11 syntax.nominal dependent="4" head="buttons"
@w12 syntax.nominal dependent="How" dependent="many" head="buttons"
@w13 syntax.clause form=interrogative auxiliary="does" verb="have" complement=$w12 subject=$w14
@w14 syntax.nominal head="Eva"
@w15 syntax.clause form=nonfinite verb="left"
@w16 syntax.relation from=$w12 to=$w15
```

When it is loaded, the machine adds one wire per number word (`q1` = 3 shelves, `q2` = 3 buttons, `q3` = 4
buttons). That is a fixed rule, not learning.

## Stage 1: discovery (search, no learning)

Goal: a sequence of calls that, executed on the machine, ends with the answer.

The steps say "multiply 3 by 3, then subtract 4 from 9". The search only has to find **which wires** hold those
values. Here that is not obvious: two wires hold 3 (3 shelves, 3 buttons). The twin problem settles it: on the
twin's numbers only one reading gives the twin's answer. Result:

```sop
@t1 tool.mul a=$q1 b=$q2
@t2 tool.sub a=$r1 b=$q3
@t3 tool.halt answer=$r2
```

The trace is accepted only after it is **replayed on a fresh machine** and halts with 5. A trace that does not
replay is thrown away. Nothing has been learned yet; this is ordinary search plus a check
([details](DS04-self-learning.md)).

## Stage 2: example making

The trace is replayed once more. Before each call, the machine is asked: *which calls could be made now?*
(`Featurizer.featurize(vm)`). The answer is a list of every TWire with every combination of wires its typed
parameters accept. One training example is:

```text
(the candidate list, as a matrix of integers;  the index of the call the trace took)
```

For this problem:

| Step | Candidates | Integers per candidate (at most) | Index taken |
| ---: | ---: | ---: | ---: |
| 1 | 30 | 48 | 9 (`tool.mul a=$q1 b=$q2`) |
| 2 | 49 | 48 | 17 (`tool.sub a=$r1 b=$q3`) |
| 3 | 74 | 48 | 64 (`tool.halt answer=$r2`) |

So one problem gives three examples. The 600 training problems give 1,747.

### What the integers are: features

The exact path from a wire's type, keys, values and references to these integers, and back from a
score to a call: [The model in SOP terms](DS15-model-in-sop-terms.md).

The model cannot read wires. Each candidate call is described by a list of **features**: small facts about the
call, each turned into an integer. For `tool.mul a=$q1 b=$q2` at step 1, the facts come from the circuit:

```text
a = $q1 (3): ['u:shelves', 'v:has', 'role:c', 'k:q']
             counts shelves, its clause's verb is "has", it is a complement, it is a number of the text
b = $q2 (3): ['u:buttons', 'v:are', 'role:c', 'mo:in', 'th:shelf', 'k:q']
             counts buttons, verb "are", complement, a relation "in" leads from it to "shelf"
the question: ['qv:have', 'qh:buttons']
             verb "have", asks for buttons
```

Every fact is combined with the TWire's name, so "`tool.mul` and parameter a counts shelves" and "`tool.sub` and
parameter a counts shelves" are different features. Besides the words, a candidate gets features for: same
unit or not, same sentence or not, which value is larger, whether a divides evenly, whether a wire is a number
of the text, from the KB or computed, whether it was used already, whether it is the latest result, and the
step number. The full list is in `Featurizer.featurize`.

Each feature becomes an integer by hashing:

```python
index = (twire_code * 1000003 + slot * 7919 + token_a * 104729 + token_b * 1299709) % 2**18
```

`slot` says which kind of fact it is, `token_a` and `token_b` are the numbers of words in a vocabulary (a word
gets the next free number the first time it is seen). Two different facts can land on the same index; with
2^18 = 262,144 places and a few thousand facts in use, that is rare and harmless. Rows shorter than the
longest are padded with index 262,144, whose weight is always 0.

## Stage 3: fitting (the machine learning)

The model is one array of 262,145 floats, `w`, all 0 at the start.

**Score.** A candidate's score is the sum of the weights of its features:

```python
scores = w[M].sum(axis=1)          # M: candidates × features (integers); one score per candidate
```

**Probability.** Scores become probabilities that add up to 1 (the "softmax"): the larger a score is than the
others, the closer its probability is to 1.

```python
p = np.exp(scores - scores.max()); p /= p.sum()
```

**Update.** For each example, the weights move so that the taken call gains probability and the others lose
it:

```python
p[taken] -= 1.0                              # now: p - target  (target = 1 for the taken call, 0 for others)
for each candidate c:
    for each feature f of c:
        w[f] -= rate * p[c]                  # taken call: w[f] rises by rate × (1 − its probability)
                                             # other call: w[f] falls by rate × its probability
```

In words: the features of the right call get more weight, the more so the less sure the model was; the
features of a wrong call lose weight in proportion to how much the model liked it. A call the model already
ignores changes almost nothing. This is the whole learning rule (`Policy.fit`, a few lines of numpy).

**Passes.** All examples are visited in random order, 8 times, with `rate` = 0.3 shrinking each pass (0.3,
0.2, 0.15, …). On 1,747 examples this takes a few seconds on one CPU core.

## What comes out

| | |
| --- | --- |
| The model file | `model.npz`, written by `Policy.save`: the 262,145 weights, the vocabulary (323 words here), the featurizer settings. 76 KB. |
| Non-zero weights | 6,741. Every one of them belongs to a fact that occurred in a training example. |
| What is not in it | No rules, no text, no copies of the problems. A word never seen in training has no number and therefore no weight. |

The vocabulary must travel with the weights: feature indices are computed from word numbers, and a word's
number depends on the order of first sight. `Policy.load` restores both.

## What training does not do

- It does not invent new TWires or rules. It learns **which existing call to choose**.
- It does not learn from problems without a found trace. Those are skipped (and counted).
- It does not check the answers of the problems; discovery and replay do.

## Larger models, same pipeline

A neural model ([The model](DS05-model.md)) replaces only stage 3 and the hand-written features: it computes its
own description of each candidate from the wires, and it is fitted by the same rule (raise the taken call,
lower the others), with a GPU instead of numpy. Stages 1 and 2, the examples, and the way the model is used
at solve time do not change.
