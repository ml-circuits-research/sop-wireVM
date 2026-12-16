# E25 · A single VSA point for a whole wire

We trained wireVSS and pointVSA on the same 1,594,773 reply wires, then varied depth, unbinding supervision and context access.<br>
wireVSS identified the true SODA context 30.1% of the time versus 26.8% for pointVSA. The more extensively pretrained E18 reference reached 47.9%.<br>
Keep E18 in the demo. Single-point experiments are research builds, with distinct tests for novelty, memory and free conversation.

## What a point represents

The input has a 2,048-component continuous field bundle and a 384-component lexical
channel of bipolar codes. Each type and arity gets an atom. Each ordered key includes
the schema type, slot domain and index. Binding a literal, enum or relative reference
to the indexed role uses elementwise multiplication. Bundling sums and normalizes.
A linked term can use resolved earlier wires and the incoming roles of earlier sources.
No later content is available. See [Fields](../../wirevm/fields.py).

[pointVSA](../../wirevm/point.py) projects a causal Transformer state to one normalized
2,048-component output. The primary loss is one minus cosine with the next wire
point, sentence end or turn end. The conditionals selecting a legal wire come from
the [unbinder](../../wirevm/compose.py). It reads the type, arity, keys and values,
preserves repeated slots and resolves reference constraints. The vocabulary contains
literal atoms, extended by user input. No wire inventory is used during inference.
The decoded wire reenters history as a newly composed point. circuitVSS instead
predicts one point for the whole reply. wireVSS predicts type, fields, values and
a source pointer using a recurrent head, then composes and unbinds a wire.

## Training

[Modules](modules.csv) are independent sources. The 32 SODA identifiers are storage
shards, without topic labels. The E16 selection filters for short reactions, limits
repeated answers and keeps only the adjacent pair. The 116,159 pairs contribute
748,559 answer wires. Six E18 sources add 73,354 examples and 846,214 answer wires.
All 189,513 samples have 3,533,385 wire occurrences across roles before additional
practice prefixes. Repeated occurrences are included. The E24 exercises are excluded.

The four from-scratch runs share the E18 schema and literal inventory but start with
random weights, the same 384-wide causal stack, batch order, schedule and frozen
decodeNL. We verified the SHA-256 of ordered action and source tensors across runs
as `df493f023093cb3fd45ac20c22bdccc1d5e9f61a296c5026c128f0d28436857a`.
wireVSS includes its existing auxiliary lexical alignment loss. Different objectives
and heads mean this compares strategies. The estimates are conditional on one seed.
The 12-layer stack adds residual blocks with zero outputs at initialization.
The pointbind variant adds a training-only loss against other literal atoms in
the minibatch after unbinding with the known training role. It skips copy actions.
The model still emits just one point. Times are concurrent wall times including
intermediate saves, excluding batch construction and final evaluation.

| Run | Parameters | Updates | Time | Context top 1 | Choice perplexity |
|---|---:|---:|---:|---:|---:|
| pointVSA | 12,431,744 | 9,492 | 394 s | 26.81% | 4.000 |
| pointVSA 12 layers | 23,078,528 | 9,492 | 502 s | 26.92% | 3.996 |
| pointVSA with unbinding loss | 12,431,744 | 9,492 | 411 s | 27.68% | 3.989 |
| wireVSS | 12,900,672 | 9,492 | 601 s | 30.08% | 3.927 |
| E18 direct reference | 12,900,672 | earlier training | — | 47.95% | 3.335 |

Depth gained 0.11 percentage points with a descriptive paired 95% interval of
−1.63 to +1.96. The wireVSS advantage over the basic point predictor was +3.27
points (+0.75 to +5.71). [Intervals](intervals.json) use 5,000 shard bootstrap
resamples with fixed context alternatives. Reused distractors and training-seed
variation are outside these intervals. This is a development comparison.

## Fit and context

The [SODA panel](panel.json) has 4,096 previously excluded test dialogues.
1,024 are calibration only. The 3,072 evaluation dialogues are separate from
calibration, with 512 used for free generation. They use the first six alternating
messages. We restrict lengths to avoid truncating the first three in scoring.
SODA is synthetic dialogue. Held-out conversations can share common phrases.

* [Fit](fit_gap.py) compares 531 separate calibration pairs to 531 selected training
  pairs matched on both input and output position counts. At step 2,000 the training
  sample is drawn from the planned pool and includes unseen examples. From step 2,000
  to 9,492 the calibration cosine loss falls from 0.287 to 0.235 for six layers and
  0.290 to 0.240 for twelve. Training pool losses finish at 0.236 and 0.242.
  wireVSS action negative log likelihood falls from 0.913 to 0.699 on calibration.
  These trends give little evidence of a capacity ceiling after one pass.
* [Choice](likelihood.py) holds the second true reply fixed and ranks the true
  three-turn prefix against three alternatives drawn from the same partition.
  The true earlier assistant reply is supplied. All four histories and two
  ablations must allow the target literals, leaving 861 calibration and 2,630
  evaluation examples. Cost is mean point cosine loss or mean action negative log
  likelihood including conditional pointer cost. A single inverse temperature
  selected on calibration turns the four costs into probabilities. Choice
  perplexity is 4 at uniform prediction. Its optimum for baseline pointVSA was
  uniform. Top 1 uses raw costs with fractional tie credit. Action perplexity
  is internal to wireVSS. Neither quantity measures word or BPE perplexity.
* [History](history.py) changes only the first exchange, using a different one
  with exactly as many positions, keeping the current user message and response.
  On 2,633 representable pairs, preference for the real history is 51.3% for
  pointVSA and 51.4% for wireVSS versus E18 at 57.0%. Simply dropping history
  changes absolute positions and the number of turns. That separate diagnostic
  appears under prior in the likelihood reports.

## Where errors arise

[Recovery](recovery.json) passes 5,814 original points into the unbinder with the
correct earlier prefix. Every one of 5,741 representable wires comes back exactly,
including 672 with repeated keys and 2,909 with references. Another 73 need unavailable
values. This check isolates unbinding given a true point and excludes stopping and
natural-language realization. Predicted points are much less precise.

[Proximity](proximity.py) tests text slots with the gold keys and true earlier
wires. This isolates literal selection under ideal structural conditions. The most recent eligible source literal wins if cosine is at
least 0.03 and within 0.05 of the best available value. These cutoffs maximize
exact matches on calibration only. On 49,502 test decisions the baseline goes
from 5,988 to 6,346 correct (709 gains, 351 losses). The auxiliary unbinding
loss scores 6,829 before recency and 7,234 with it. On free generation the
recency switch increases current-detail overlap from 1.4% to 10.1% while valid
syntax falls from 74.2% to 73.6%. Copying an irrelevant detail can raise overlap.
Keep this option off by default.

The point-4 and point-16 files refer to an earlier, separate E24 plus E18 pilot.
The circuit and point-4 policy files used only E24 calibration and held-out tasks.
No pilot checkpoint initializes the large comparison.

## Memory interventions

[Transfer](transfer.py) starts with 11,643,264 parameters of the E16 wave 22 mixed
encoder. It replaces the field and pointer heads with a new projection. The adapter
and stack train on all 73,354 E18 brief examples using the auxiliary unbinding loss.
This intervention inherits extensive additional pretraining. A separate from-scratch
memory-only control trains on paired-recall and practice-values (16,013 examples,
336,573 wires, 131,284 target wires). Both score zero on strict recall of one value.

[Attention](attention.py) freezes the transfer model and fits 74,305 parameters
on another pass through those same six rehearsal modules. Training signals are
23,149 positive source positions plus supervised decisions to project a fresh
point. At inference the network blends the freshly projected point with a causal
attention sum over earlier input points. It emits a single vector. On 100 reserved
three-turn dialogues the final reply matches exactly 67 times, including 64/89
when the value is absent from the final user message. The model can transfer a
whole nominal containing more than the requested word. E18 gets 90/100.

[Rebinding](rebind.py) freezes that network and learns 315,456 extra parameters.
It uses eight passes over 23,041 training positions with source alignment in
the two memory modules. The source and destination states predict a diagonal
binding vector and an additive bundle. The result is a transformed source point.
Training has aligned sources. Inference uses the attention-weighted prefix.
No target key, task ID or output string enters the predictor. The new run
recovers 84/100 (75/89 from prior input). It fixes 19 errors and introduces
two. The partly reused evaluation panel motivated this intervention. It is
a development result. Its general dialogue repetition rate stays near 13%.

[The compact research checkpoint](../../models/chat-e25-point.zip) uses 12,821,505
parameters in the predictor. The 14,848,290-byte ZIP contains the quantized
predictor and frozen decoder. It needs the separate reader. It is available
through Python. Browser export still supports only wireVSS.

```sh
python -m wirevm.converse --models models/chat-e25-point.zip --ask 'You can call me Josin.' --ask 'Am I talking to a person?' --ask 'What was what you call me? No other words.'
```


A [fresh check](fresh-codes.json) replays two phrasings for each of 48 generated
six-digit codes prefixed by BK, with an unrelated intervening question. The
same reader and models run with no further training. Each column counts exact
single-value replies ignoring case and punctuation. The second request changes
both wording and the instruction to answer briefly. Only two prompt forms
were sampled, so the effect cannot be attributed to any one word.

| Model | What is my code? Code only. | Which identifier did I give you? Reply with just the identifier. |
|---|---:|---:|
| E18 direct | 43/48 | 38/48 |
| Attention | 43/48 | 11/48 |
| Rebinding | 43/48 | 8/48 |

This is a substantial loss of robustness. Rebinding helps separate the value
from its previous role but does not reliably recognize when to retrieve it.

## Evaluation protocol

[Generation](generation.csv) uses the same direct greedy Python path on CPU with
a shared frozen decodeNL. We replay three user messages for each of 512 SODA
sessions. The model sees its own previous answers. Later prompts came from the
original script so they can diverge from the generated conversation. The existing
social panel contains 131 turns after grouping. These two sets are reported separately.
Both are development diagnostics. No human grades enter the loss.

The 24 generation measures include empty and incomplete turns, question and echo
rates, repeated sentences and bigrams, word and wire counts, single-word replies,
context trimming, factor drift, repeated answers, repeated questions, lexical
continuity, diversity, concentration in ten replies and syntax validation. Drift
is meaningful only for wireVSS. The official syntax validator runs locally.
A lexical detail occurs in fewer than 1% of calibration utterances. Anchor counts
any shared detail with the latest user. New detail excludes previous user details.
Only old counts sharing a previous detail without a current one. A correct reply
can score zero. Compare [reference replies](reference.json) for scale.

[Memory and tone](memory.csv) use controlled pairs. Tone coverage requires an
exact normalized match in the predeclared tone mapping, so unrecognized answers
remain unknown. Insensitivity counts identical answers across opposite prompts.
A tone match alone cannot certify relevance.

## Novelty

[Inventory](novelty.csv) compares complete nonempty answers against both user
and assistant circuits in all 189,513 samples of the mixed run. The program
verifies all 3,533,385 wire occurrences, including the 1,594,773 supervised ones.
Additional prefixes reuse existing turns. The full pool is a conservative
superset for the 2,000-step checkpoints. This is predictor novelty. The shared
reader, vocabulary and decodeNL have their own data. The index is never used
to generate answers. We exclude transferred predictors from this comparison
because of the additional pretraining exposure.

Local comparisons ignore case, IDs and reference offsets, preserving ordered
slots, repeated keys and typed values. Shape also masks literals. Circuit
comparisons retain relative reference offsets. Literal pairs join two values
in one wire. Edge pairs join literal roles across a directed, named reference.
Neither counts independent facts. Long malformed wires can multiply pair
counts. A syntactically complete output can be nonsensical.

From step 2,000 to 9,492 the baseline point model grows from 5 to 132 distinct
unseen wires, including 20 unseen shapes at the end. For example, the early
clause with verb "sounds" and modifier "pillows" was already wrong before
decodeNL. These novelty rates require a separate contextual judgement.

For the matched wireVSS run, 47 of 7,777 generated wires are absent from
the inventory, yielding eight distinct new wires and zero new masked shapes.
An example is the short clarification “Chloe?” after the speaker mentions a note
from Chloe. The input nominal has head "Chloe" and the output fragment has
modifier "Chloe". This is a plausible reuse of the name in a new role. The
12 distinct new lexical edge pairs also include errors such as joining
"careful" to "money". The [E23 knowledge pilot](../e23_knowledge/README.md)
provides a complementary test of combining two known facts into one reply.

## Masked review

[Thirty first turns](blind.json) drawn from the 512-session panel were judged
once by the assistant doing this experiment. The order was shuffled per prompt,
identities hidden and identical answers shown once. The judge had already seen
some outputs and could recognize patterns. This is an exploratory review,
without independent human annotation. N means natural, G generic but acceptable
and O odd, empty or off topic. The [grades](ratings.csv) are used for reporting only.
Run blind.py show to produce a local CSV of the shuffled responses and prompts.
Run blind.py report to apply the recorded grades in displayed candidate order.

| Run | Natural | Generic | Odd | Plausible /30 |
|---|---:|---:|---:|---:|
| E18 | 8 | 9 | 13 | 17 |
| Matched wireVSS | 0 | 6 | 24 | 6 |
| pointVSA | 0 | 1 | 29 | 1 |
| pointVSA with recency | 0 | 1 | 29 | 1 |
| pointVSA 12 layers | 0 | 0 | 30 | 0 |
| pointVSA with unbinding loss | 0 | 0 | 30 | 0 |
| Transfer, attention and rebinding, each | 4 | 8 | 18 | 12 |

The short reaction pairs are a poor substitute for broader dialogue pretraining.
To test this directly, vary earlier SODA turns while holding the final training
response and total updates fixed. Reserve fresh phrasing families for evaluation.

## Reproduction

Run from the repository root with PYTHONPATH=. and the project environment.
Use the sibling compressed dataset and local E16 selected pairs and batches,
E18 brief batches and checkpoint, and the E23 frozen decodeNL package. Refer
to [E16](../e16_transfer/README.md), [E18](../e18_topics/README.md) and
[E23](../e23_knowledge/README.md) for those prerequisites. Model ZIPs, individual
answers and cached inventories stay in WIREVM_DATA unless explicitly released.
The local syntax validator requires the sibling nlu-demo build.

```sh
U=experiments/e25_point
python "$U/modules.py"
python "$U/panel.py"
python "$U/learn.py" --mixed point point12 wire pointbind
python "$U/learn.py" --modules memory point
CUDA_VISIBLE_DEVICES='' python "$U/recall.py" point-mix-3120f1b49415-801
python "$U/transfer.py"
python "$U/attention.py"
python "$U/rebind.py"
python "$U/recovery.py"
python "$U/proximity.py" point-mix-9492 pointbind-mix-9492
finals="point-mix-9492 point12-mix-9492 wire-mix-9492 pointbind-mix-9492"
other="e18 pointwarm-3670 pointattention-3670 pointrebind-8"
early="point-mix-2000 point12-mix-2000 wire-mix-2000"
python "$U/likelihood.py" $finals $early $other pointbind-mix-2000
python "$U/history.py" $finals $other
python "$U/fit_gap.py" $finals $early e18 pointwarm-3670 pointbind-mix-2000
python "$U/uncertainty.py"
CUDA_VISIBLE_DEVICES='' python "$U/fresh.py"
CUDA_VISIBLE_DEVICES='' python "$U/generate.py" $finals $early $other point-mix-9492-recent
python "$U/quality.py" $finals $early $other point-mix-9492-recent
python "$U/novelty.py" build
python "$U/novelty.py" $finals point-mix-9492-recent point-mix-2000 wire-mix-2000
python "$U/report.py"
python "$U/blind.py" show
```

For a subset use --modules with exact names or families, for example
`--modules soda,continuity,paired-recall`. A selection digest separates runs.
The 9,492-step novelty index applies only to the full pool.
