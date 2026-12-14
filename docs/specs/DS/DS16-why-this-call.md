[Specifications](../README.md) › DS16 Why this call

# Why this call and not another: components and the basis of a decision

> **DS16.** Explains M0, now archived: how the basis of its choice was shown.
> **Requirements:** [UR-23](../UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors), [UR-17](../UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire), [UR-22](../UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values), [UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers) · **Functions:** [FS-04](../FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire), [FS-21](../FS.md#fs-21-saying-why-a-call-was-chosen) · **Qualities:** [NFS-03](../NFS.md#nfs-03-a-small-fast-efficient-model-no-llm-at-run-time), [NFS-12](../NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model)

## Abstract: the request, in the owner's words

> "I did not understand how it is contextual: is it based on WMem? And honestly I still have not understood how you get the wire out of the prediction. Also, how was the size of the model chosen? I would prefer that you try the explanation once more, as an engineer, without skipping steps. The eternal question is 'why' and 'how, on what basis'. Leave the kitchen metaphors; we can speak in terms of architecture and components." ([UR-23](../UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors))

> "Without an LLM, how is the decision made about which parameters must be given to a TWire call?" ([UR-17](../UR.md#ur-17-choosing-the-parameters-of-a-call-without-an-llm))

> **About the model on this page.** This page explains M0, the first model, which looked at a list of hints written by hand. M0 is no longer part of the machine: it is kept in `experiments/baseline_m0/policy_m0.py` only to reproduce experiments E1 to E7. The machine's model is now `wirevm/model.py`, which looks at whole wires as vectors and knows no key or wire type ([Three architectures](DS32-three-architectures.md)). What this page says about the machine, the list of legal calls and training on verified steps still holds; what it says about features and hints describes M0.

This page: the components that take part in choosing one call, what each one gets and gives, and, on a real
case, the exact basis on which one call wins. No metaphors. Code: `wirevm/schema.py`, `VM.candidates`,
`experiments/baseline_m0/policy_m0.py` (`Featurizer`, `Policy.explain`). Run `python3 experiments/e1_toy/why.py` to see the case
below; `--step 2` for the next step.

## The components

```text
 schemas/*.sop ──▶ [1 Contracts] ──▶ [2 Menu builder] ──▶ [3 Describer] ──▶ [4 Fact encoder] ──▶ [5 Scorer] ──▶ [6 Selector] ──▶ [7 Executor]
                                          ▲                    ▲                                      ▲                               │
                                          └──── WMem ──────────┴──────────────────────────────────────│───────────────────────────────┘
                                                                                                [8 Trainer] (offline: sets the weights)
```

| # | Component | Gets | Gives | Code | Learned? |
| --- | --- | --- | --- | --- | --- |
| 1 | Contracts | the `tool.param` wires of the schema | for each TWire, its parameters in order and what each accepts (`num`, `nominal`, `fact`, `wire`) | `wirevm/schema.py`, `twires.register` | no |
| 2 | Menu builder | WMem, the contracts, the TWires the model is set up for | the list of calls the machine accepts now: `[(twire, {key: wire id})]` | `VM.candidates`; `Featurizer.featurize` builds the same list vectorised | no |
| 3 | Describer | WMem, the trace, one wire | the words reached from the wire along fixed reference paths (`u:buttons`, `mo:in`, …) | `Featurizer.static`, `describe` | no |
| 4 | Fact encoder | a call from the menu and the descriptions of its parameter wires | one row of integers: the facts about that call, hashed | `Featurizer.featurize` | no |
| 5 | Scorer | the rows, the weight table | one number per call: the sum of the weights at its row's integers | `Policy.probabilities` | **the weight table is the only learned part** |
| 6 | Selector | the scores | one index (or none: abstain; or several: thinking) | `Policy.choose`, `think.explore` | no |
| 7 | Executor | the call at that index | new wires in WMem, a call wire in the trace | `VM.step`, the TWire's code | no |
| 8 | Trainer | traces of solved problems | the weight table | `Policy.fit` | — |

Everything except the weight table is ordinary, deterministic code. The decision is made in component 5 and
nowhere else.

## 1. Contracts: what the menu is built from

Each parameter is declared in the schema twice: the key holds a reference (`core.slot`), and the referred
wire must be of a kind (`tool.param`):

```sop
@tool.mul.a core.slot of=tool.mul key=a kind=ref required=true
@tool.mul.a.accepts tool.param twire="tool.mul" key="a" position=1 accepts=num
```

`register` takes a TWire's parameters from these wires; code that declares other parameters is refused
(`tests/test_policy.py`). sopworld loads the same file.

## 2. Menu builder: all allowed calls, none chosen

For every TWire the model is set up for: for every parameter, the WMem wires whose kind it accepts; then every
combination with one wire per parameter; a wire is never passed twice; for `tool.add` and `tool.mul` one order
only. Each combination is checked by `VM.check`. At step 1 of the problem below: 31 calls.

The model is offered a subset of this menu where its settings say so (for example, `tool.halt` on number wires
only, unless fact answers are enabled). The test checks that the offered calls are on the menu and that the
arithmetic part is the whole menu.

## 3 and 4. Describer and fact encoder: what is known about each call

For each call, facts such as "`tool.mul`, and parameter b has `mo:in` on its path", "`tool.mul`, a and b are 2
sentences apart", "`tool.sub`, the question has `qv:have`". At most 48 per call. How a wire's type, keys, values
and references become these words: [The model in SOP terms](DS15-model-in-sop-terms.md). Each fact becomes an
integer between 0 and 262,143.

## 5. Scorer: the decision

```python
score(call) = sum(weights[i] for i in row(call))
```

`Policy.explain(vm, name, params)` returns the facts of one call with their weights; they add up exactly to
its score (tested).

## The basis of a decision, on a real case

> Ben has 8 shelves. There are 13 stickers in each shelf. Ben gives 56 stickers to Sam. How many stickers does
> Ben have left?

Step 1. The two best calls of 31:

```text
tool.mul a=$q1 b=$q2   (8 shelves × 13 stickers)   score 8.76 = sum of 30 weights
tool.mul a=$q1 b=$q3   (8 shelves × 56 stickers)   score 3.09 = sum of 30 weights
```

The facts the two calls share add 5.30 to each, so they do not decide. The difference, 5.67, comes from the
facts that only one of them has. The largest:

| Weight | Present on | Training: on the taken call / on calls not taken | Fact |
| ---: | --- | ---: | --- |
| −1.00 | second only | 60 / 2,417 | `tool.mul`: a and b are 2 sentences apart |
| +0.90 | first only | 36 / 128 | `tool.mul`: verb of a is *has*, verb of b is *are* |
| +0.62 | first only | 36 / 267 | `tool.mul`: b has `v:are` |
| +0.62 | first only | 36 / 267 | `tool.mul`: b has `mo:in` (a relation "in" leads from its nominal: "buttons in each shelf") |
| +0.59 | first only | 246 / 6,959 | `tool.mul`: a and b are 1 sentence apart |
| −0.29 | second only | 0 / 246 | `tool.mul`: b has `v:gives` |
| −0.28 | second only | 0 / 185 | `tool.mul`: b has `cr:to` ("to Sam") |
| −0.24 | second only | 0 / 163 | `tool.mul`: verb of a is *has*, verb of b is *gives* |

Read as a programmer: the first call wins because the number b sits in a clause of the form "there are … in
each …" next to the sentence of a, and the second loses because b is a number that is given away ("gives … to").
Those are the regularities of the training problems, and the table shows each one with its count.

Step 2 (`--step 2`): `tool.sub a=$r1 b=$q3` (104 − 56) against `tool.mul a=$q2 b=$r1`. The deciding facts:
`tool.sub` with neither operand used yet (+3.53), `tool.sub` with a > b (+2.24), a is the result of a `tool.mul`
(+1.83); against `tool.mul`: it would reuse the result already used (−2.00) and multiply a product again (−1.93).

## Where a weight comes from

A weight is not set by hand and is not a ratio of the two counts. The trainer ([How training
works](DS12-training.md#stage-3-fitting-the-machine-learning)) goes through the 1,747 recorded steps eight
times. At each step it computes the current probabilities of all calls on that step's menu, then:

- every fact of the call that was taken gains `rate × (1 − its probability)`;
- every fact of each other call loses `rate × that call's probability`.

So a fact gains weight when it is on taken calls *where the model did not yet prefer them*, and loses weight
when it is on calls the model wrongly preferred. A fact that is on almost every call (taken or not) changes
both ways and ends near zero, because it does not separate calls. A fact that is on many rejected calls but
whose calls the model already ignores for other reasons barely moves. That is why `sentences apart = 1` ends
positive (+0.58) although it was on 6,959 rejected calls: among the calls of the *same* menu, the taken one
had it more often than its competitors did.

The counts in the table are therefore the evidence; the weight is what remains after all facts were adjusted
together to separate the taken call from its competitors in every recorded step.

## What this means for "why"

- **A decision is fully traceable**: menu (from the schema), facts (from fixed reference paths), weights (from
  training), sum, maximum. `Policy.explain` and `why.py` print it.
- **The basis is statistical**: a fact counts because, in the training traces, it separated taken calls from
  their competitors. If the training problems had other regularities, the weights would differ.
- **The limits follow from the components**: a regularity that needs a fact the encoder does not produce
  cannot be learned; a word never seen in training has no weight; a menu without the needed call cannot be
  rescued by any weight.
