# E16 · Does more pretraining improve free chat?

We compared wireVSS checkpoints on the same continuation tasks.<br>
The [training run](progress.json) reached 99,397,898 wires. Correct paired continuation choices rose from 396/512 to 438/512.<br>
Use [E17](../e17_review/README.md) to judge free conversations after the same two adaptation passes.

## Which model is being trained?

At the [final snapshot](progress.json), all 153 source modules have contributed
to one continuous pass through the pretraining plan. Each checkpoint normally covers four
modules. A checkpoint number is a progress counter. The optimizer, weights, step and
random number states continue across boundaries. The JSON field `epoch` on the exported
model stores this counter. The [training log](train.json) records the actual epoch as the
first part of each episode key, zero for this entire run.

| Pretraining source | Examples | Wires | Response wires |
|---|---:|---:|---:|
| SODA | 1,059,502 | 96,231,562 | 45,449,555 |
| Everyday | 1,997 | 168,405 | 111,820 |
| TinyStories | 1,796 | 206,489 | 206,489 |
| SmolTalk initial sample | 1,774 | 757,105 | 593,363 |
| Questions | 4,148 | 192,131 | 121,852 |
| Advice | 15,773 | 1,164,470 | 847,874 |
| Constraints | 8,355 | 635,721 | 407,302 |
| Rephrasing | 1,316 | 42,015 | 17,010 |
| **Total** | **1,094,661** | **99,397,898** | **47,755,265** |

These are logical wire occurrences across all roles, before overlapping windows or
control markers. The response column receives the successor loss. It includes 4,324
SmolTalk wires from 291 system messages. [E19](../e19_circuits/exposure-8192.json)
counts those messages as context only. A story is a single
continuation. The source texts total 135,287,590 whitespace-delimited words. Training
uses spaCy-direct SOP readings. The predictor receives VSA points and uses no external
semantic encoder. Held-out splits and incomplete dialogues are excluded. Some prompts
can occur in different dialogues. No global deduplication across all sources is assumed.

The E11 starting checkpoint already included 25,795,125 wires. Episodes 11–20 added
26,310,808 SODA wires over 17,791 updates in 1,890.28 seconds, about 13,919 wires/s.
These episode times include the wait for incoming manifests and batch preparation.
Data reading, independent checks and GPU training overlap. An isolated GPU throughput
measurement cannot be inferred from these times. Recreate the source breakdown with
`python experiments/e16_transfer/progress.py` from the repository root.

Three other counts refer to distinct parts of the experiment.

* The **assistant adaptation** comparison starts from checkpoints 10 and 39 separately.
  Each gets 189,513 examples (3,665,969 wires) followed by another pass over 73,354
  practice examples (1,728,473 wires). Some of this material was also in pretraining.
* The **search scorers** learn to rank candidates produced by that same adapted wireVSS.
  Their training pairs are tracked separately. The predictor and decodeNL stay fixed
  during a search comparison.
* The **131 social turns** in [smalltalk.json](smalltalk.json) are evaluation prompts.
  The current results compare E12 with checkpoint 10 after adaptation. The 90 plausible
  replies come from the latter using search with learned relevance. See [E17](../e17_review/README.md)
  for masked assessments with an updated rubric and the browser trial.

## Review guide

1. [Continuation](extend.py) resumes the E11 pure-10 optimizer, weights, RNG and step counter
   before the social exercises. It adds the rest of the pinned SODA file through shard 0144.
   The 12.9M wireVSS predictor and its 24,576 literal vocabulary stay fixed in size.
   Training uses the [same streaming loop](../../wirevm/stream.py). Each completed wave has
   an external int8 ZIP. A failed process can resume at the last complete wave.
2. [Selection](mine.py) filters adjacent SODA training turns in the first 32 shards, in either
   speaking direction. These are human dialogue roles in a synthetic corpus. The filter aims
   for short social reactions and questions. Some exchanges still presume shared experience.
   [Counts](selection.json) include 116,159 inputs and 87,839 normalized replies. This stage
   reuses observed data. The [practice batches](prepare.py) include E12–E14 exercises and
   preserve pairs. Exact normalized prompts from the panels are excluded here. Ordinary
   pretraining can contain the same prompts or related scenarios. The audit's panel_hits
   counts occurrences against all three panels and the contrast and adjective probes.
3. [Adaptation](adapt.py) applies the same assistant curriculum to snapshots 10 and 39.
   Both receive a mixed pass, then one additional focused pass through the exercise modules.
   The [batch manifest](batches.json) counts the main wires and extra context positions
   separately. [Endpoint evaluation](endpoints.sh) generates full conversations with the
   same reader inputs and decoder. The [new panel](cases.csv) was fixed before this run.
4. [Archived heuristic search](heuristic.mjs) is optional. The default continues to use greedy
   wireVSS. See [the runtime](../../browser/chat.mjs) for cache truncation and branch isolation.
   The search keeps the original path and tries up to three alternatives, each changing one
   early legal choice before continuing greedily. A copy in the original path suppresses
   branching when that reply validates. Native validity alone cannot establish relevance.
   The scorer combines the E13 lexical alignment, its difference against an empty current
   message with prior exchanges retained, a two-choice local cost, and penalties for prior
   sentence reuse, drift and incomplete termination. The coefficients are heuristic.
   The empty control changes position as well as content. The cost omits the tail of the
   vocabulary. It is a proxy for uncertainty.
5. [Vocabulary associations](lexicon.py) use smoothed co-occurrence counts over observed
   literal values. The [optional scorer](../../browser/associations.mjs) rewards direct overlap
   and associated terms with a factor of 0.3 per older user message. It has no negation logic.
   The lexical bonus stays off for the primary endpoint comparison.

## Preliminary search check

On the E14 polarity-100 model, [fixed candidate sets](polarity/fresh-search.json) gave
13 natural first choices, 15 with search, 15 with added overlap and 14 with associations
among 41 social turns. Some natural answer was available on 19 turns. These are subjective
[per-option labels](polarity/options.csv) by a single reviewer, with the same preceding search
history for every rescoring rule. The first choice in this analysis can differ from a fully
greedy session due to earlier turns. See [ranking](polarity/ranking.json) and separate
[free greedy](polarity/fresh-greedy.json) and [free lexical](polarity/fresh-lexical.json)
sessions. These results provide no release decision. The demo used E12 at this point.

## Run from the repository root

Use the [Spark setup](../../spark/README.md), E11 pure-10 training state with optimizer,
decoder-scale and a sibling nlu-demo build. The first three commands after setup can run in
separate processes. Training waits for the CSV manifests. Verification checks native syntax
and round trips independently. The external directory holds intermediate caches and weights.

```sh
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
python spark/scale-data.py --sources soda --start 32 --jobs 11
python "$I/extend.py" "$D/models"
CUDA_VISIBLE_DEVICES='' python "$I/verify.py"
python "$I/volume.py" > "$I/volume.json"
python "$I/mine.py"
python "$I/lexicon.py"
CUDA_VISIBLE_DEVICES='' python "$I/prepare.py"
bash "$I/endpoints.sh"
bash "$I/evaluate.sh" "$D/models/e14/polarity-100/browser.zip" "$I/polarity"
```

The comparison script verifies each stored judgment against the input and answer text. A
different candidate pool requires new ratings. For vocabulary-assisted generation pass
`lexical` as the mode to panel.mjs. Use `single` to compare the one-path implementation
against `greedy`. The published ZIP is independent of these experimental runs.

## Transfer and conversation quality

[Tracking](track.py) reuses the E11 panels of 192 test conversations per source. Its
[learning curve](curve.json) includes mean negative log likelihood (NLL) per supervised
decision with the reference prefix supplied. A second probe uses 512 held-out SODA
dialogues. For two prompts from the same speaker in one dialogue, score each of two
actual continuations under each prompt in isolation. The correct assignment wins if
the sum of its two losses is lower than the swapped sum. Both continuations have known
literal actions. The copy preference is disabled for this probe so each continuation
has identical actions under the two prompts. [Paired comparisons](paired.json) count
changes on the same dialogues. The sign tests are exploratory, with repeated looks.
The probes do not measure whether a generated reply sounds plausible.

At 25,795,125 versus 44,205,613 pretraining wires, SODA NLL fell from 0.86448 to
0.79865, Everyday from 1.78996 to 1.71210 and assignments improved from 396 to
419 of 512. The gain included 66 recoveries and 43 regressions. On the smaller
checkpoint, subsequent mixed then focused adaptation gave 417 then 355 assignments.
[Recall exercises](wave-10/focused/recall.json) improved from 66 to 91 of 100 between
those adaptation stages. Exercise prompts share families with training.

### Primary small-talk measure

[Results](results.json) count plausible answers on 41 social turns with rVSS and free
history. A natural response or a generic but credible reaction passes. Clarification
and deflection are fine. We count abrupt topic changes, contradictory reactions, loops
and broken text separately. Punctuation and task completion have no weight here. We
also report the ten entirely social sessions of four turns each, omitting the isolated
social turn inside a memory exercise from that denominator. The E12 baseline uses the
published ZIP with the current repetition guard. These are subjective ratings by a
single reviewer who has seen the variants. The panel is small and used for development.

| Browser run | Plausible / 41 | Generic among plausible | Entire sessions / 10 |
|---|---:|---:|---:|
| E12 social | 18 | 11 | 1 |
| Wave 10 focused, direct | 19 | 7 | 1 |
| Wave 10 focused, searchVSS | 21 | 8 | 1 |
| Same search with learned relevance | 28 | 9 | 2 |

For the last row we also reviewed every generated candidate with its actual preceding
transcript. On 39 turns there was at least one plausible option, including 11 of the
13 misses. This is an upper bound conditional on those particular histories. Changing
an earlier choice can change later candidates. The [rating file](plausibility-fresh.csv)
keys judgments by the entire transcript through the candidate. The older exercise
criteria in [judge.py](judge.py) remain separate diagnostic results.

The optional [relevance model](relevance.py) uses two projections of VSA summaries,
one for the message with recency-weighted user and assistant history and one for the
reply. It was trained on 304,175 [aligned examples](vectors.py) with in-batch negatives.
Its [gzip distribution](relevance.json) is 961,862 bytes. The browser adds four times
the cosine score to the existing search score in rerank mode. [Parity](parity.json)
checks the quantized projections on 64 combinations against Python. The fixed E14
candidate sets still yield only 15 natural choices using this term.

### Reproduce the added checks

Run from the repository root after the earlier setup. The tracking and browser loops
can run alongside training in separate shells. The relevance model needs the prepared
batch cache. Run rescore.mjs after rerank.sh has written polarity/shadow.json.

```sh
python "$I/track.py" "$D/models" --watch
python "$I/paired.py" > "$I/paired.json"
bash "$I/base.sh"
CUDA_VISIBLE_DEVICES='' python "$I/vectors.py"
python "$I/relevance.py"
bash "$I/rerank.sh"
node "$I/rescore.mjs" > "$I/polarity/ranking.json"
mkdir -p "$I/social"
node "$I/panel.mjs" ../nlu-demo/docs/build/wire/social.zip rvss "$I" greedy "$I/social/fresh-greedy.json"
python "$I/plausible.py" fresh full --options wave-10/focused/fresh-rerank
python "$I/report.py" 10 > "$I/results.json"
```

Use the same command with `rate` followed by one code per displayed item to record
additional judgments. The codes are n (natural), g (generic), t (off topic), c
(contradiction), r (loop), b (broken). Use `report.py 10 39` for both endpoints.

## How often does the chat sound strange?

The [side-by-side transcripts](wave-10/transcripts.csv) cover all 32 entirely social
sessions with rVSS. [Totals](smalltalk.json) also include seven social prompts inside
four sessions which test memory, for 131 social turns across the E13, E14 and E16 panels.
Each run receives the same user messages and its own preceding replies. Earlier panels
have been used for development. These estimates describe these scripts only.

| Model | Natural | Generic but plausible | Off topic | Contradiction | Loop | Broken | Full sessions passing |
|---|---:|---:|---:|---:|---:|---:|---:|
| E12 public weights | 15 | 33 | 55 | 13 | 12 | 3 | 1/32 |
| Wave 10 focused direct | 46 | 26 | 33 | 18 | 7 | 1 | 2/32 |
| Wave 10 focused search with relevance | 51 | 39 | 27 | 12 | 1 | 1 | 5/32 |

The gain in plausible replies for learned search versus direct generation was
13.74 percentage points (descriptive paired session bootstrap interval 6.35 to 22.22).
The reviewer sees the replies, including earlier turns. A loop is a distracting
repetition, including recurring parts of a reply. Exact duplicate counts in the
diagnostics are independent. For example, encouragement to keep practicing made sense
in the flute conversation and sounded misplaced after a complaint about loneliness.
No external tool answers were required.

### Additional search experiment

[Adjacent training data](adjacent.py) include both speaking directions in training
dialogues from SODA and four existing social practice sources. Panel prompts are
excluded by normalized comparison. Each input contains the lexical channels of the
first twelve nonempty wire points in each turn, with repeated values preserved in the
bundle. The [training script](compatibility.py) projects each channel before pooling
and learns two heads with in-batch negatives. A per-shard index is only a cache of
these vectors. The [browser scorer](../../browser/compatibility.mjs) sees points
from the current user message and the generated candidate. It adds its cosine score
to the existing history-aware relevance term, retaining the same four-path limit.
Only the score changes. Subsequent choices can alter the history.

At 32 and 64 natural shards the [additional model](compatibility.json) preferred
475 and 477 of 512 correct assignments on the isolated dialogue test, respectively.
Free generation with the same wave-10 focused weights gave 26 then 22 plausible
turns out of 41 versus 28 without this additional term. The additional term stays
experimental. The [32](parity-32.json) and [64](parity-64.json) projection checks
compare the quantized JavaScript and Python scores.

```sh
bash "$I/public.sh"
python "$I/smalltalk.py" 10 > "$I/smalltalk.json"
python "$I/transcripts.py" 10 > "$I/wave-10/transcripts.csv"
CUDA_VISIBLE_DEVICES='' python "$I/adjacent.py"
python "$I/compatibility.py"
bash "$I/compare-adjacent.sh"
python "$I/plausible.py" fresh summary wave-10/focused/fresh-adjacent-{32,64}
```

The last three training and inference scripts can run in separate shells. The second
waits for each group of cached sources. The third waits for the corresponding models.
The full 145-shard comparison is pending.


## Final pretraining comparison

Measured with [the continuation evaluation](curve.json) and [paired sign tests](paired.json).
The two likelihood columns use the same 192 conversations in each domain. Lower is better.

| Checkpoint | Wires | True continuation preferred / 512 | SODA field NLL | Everyday field NLL |
|---:|---:|---:|---:|---:|
| 10 | 25,795,125 | 396 | 0.86448 | 1.78996 |
| 13 | 33,696,365 | 407 | 0.82795 | 1.7468 |
| 17 | 44,205,613 | 419 | 0.79865 | 1.7121 |
| 21 | 54,719,350 | 432 | 0.76643 | 1.69515 |
| 25 | 65,226,554 | 431 | 0.74973 | 1.68763 |
| 29 | 75,728,702 | 433 | 0.73994 | 1.66088 |
| 33 | 86,237,688 | 426 | 0.72968 | 1.66072 |
| 37 | 96,740,173 | 443 | 0.71393 | 1.64715 |
| 39 | 99,397,898 | 438 | 0.7256 | 1.64798 |

Relative to checkpoint 10, the final model gained 79 correct continuation preferences and lost
37. It recovered 33.53% of the exact SODA target wires under teacher forcing, up from 23.42%.
A decision here compares two authentic continuations from the same conversation. The model
does not have to compose its own answer. Checkpoint 37 slightly outscored the endpoint
on both SODA measures. The end-to-end comparison keeps the planned endpoint, 39.
