# Independent requests in toolVSS

We let an agent request whole, disjoint pieces of information in a different order or together, then trained it on executable alternatives.<br>
Across five pairs, test completions rose from 65 to 74.4 out of 1,254 historically long paths. Eight of the 9.4 additional completions used one intervention.<br>
Retain the evaluation and keep the policy offline. Deeper planning remains unproven and unsolicited service questions increased.

## What changed in the measurement?

In [historical replay](../matched_interventions/README.md), asking two relevant questions together ends the path if the recorded system asked them separately. The continuation is unknown. We made that assumption explicit and added a second, conditional measurement.

The [host](independence.py) uses a contiguous block of plain requests that starts at the opening, before the first operation. It checks for a single service, disjoint field sets, no examples, no repeated field from the opening and replies consisting exclusively of simulator INFORM actions for exactly those fields. A confirmation, hints or an extra detail close the block. The policy never sees these annotations, the number of eligible steps, the future answer or the recorded system text. These checks concern field identities. Discourse dependencies may still exist.

The agent can elicit whole original replies with a request for the exact union of their fields, up to the existing three-field limit. No source is reused or split. [Complete messages](../../wirevm/tools/message_batch.py) retain the reader's circuits and references. A combined reply is presented in source order and in a separate run with the internal message order reversed. Require exact completion under both orders for the main measure. An unmatched question is still unknown, stopping is separate, and a premature or incorrect operation is wrong. All remaining interventions, drafts and the first operation must match. No service is invoked. Neither natural wording nor later calls are evaluated.

**Measurement alone matters.** With the original weights, the initial test run recovers 62 conditional successes beyond the nine recorded paths. Calling the difference between nine and 84 an improvement due to training would misattribute those 62. All 62 involve combining questions. No order-only alternative adds a success in the initial test pair.

## What changed in training?

The [protocol](protocol.md) keeps the [original observer](../matched_interventions/README.md), normalization, 25,218 parameters and 34,103 positions per pass. Of 16,142 training dialogues, 3,331 have a candidate block and 1,550 allow additional executable traces. Enumeration visited 44,740 states, retaining 2,643 order-only alternatives and 3,516 with a combined request. In 137 dialogues an alternative reaches the exact operation even though the historical path was unsupported. The public observer must supply the exact proposal for every accepted alternative. The simulator's record judges it. No human or language model supplies new labels.

Each pass draws one route per dialogue from the original plus its verified alternatives. Every dialogue keeps its original position budget. Short routes repeat positions and long routes can provide a sample of their positions. The original stop labels remain possible. Both policies use 1,608 updates in 12 passes on the GB10. The first augmented weights occupy 96,848 compressed bytes and stay in external storage. [Training counts](training.json) · [Schedule hashes and fit](fit.json).

## First pair, before checking initialization

| Outcome | Development original | Development augmented | Test original | Test augmented |
|---|---:|---:|---:|---:|
| Historically long paths | 769 | 769 | 1,254 | 1,254 |
| Eligible for alternatives | 505 | 505 | 702 | 702 |
| First user reply obtained on long paths | 306 | 313 | 380 | 402 |
| Exact historical long paths | 12 | 15 | 9 | 11 |
| Additional completions under both response orders | 60 | 68 | 62 | 73 |
| Combined total on long paths | 72 | 83 | 71 | 84 |
| All historical completions | 704 | 729 | 1,256 | 1,278 |
| All completions under both orders | 764 | 797 | 1,318 | 1,351 |

The primary paired gain is 13 with zero losses on test, +1.04 percentage points [0.48, 1.59]. Development gains 11 with zero losses, +1.43 [0.65, 2.34]. The first pair passes the primary comparison. It fails adoption. In source order, wrong calls rise from 329 to 330 on test, and any service contact on 5,000 isolated SODA messages rises from 2,727 to 3,238.

| All 4,201 test episodes, source order | Original | Augmented |
|---|---:|---:|
| Exact historical path | 1,256 | 1,278 |
| Exact conditional alternative | 66 | 75 |
| Wrong proposal | 329 | 330 |
| Unsupported intervention | 1,246 | 1,350 |
| Stop | 1,304 | 1,168 |

Each column partitions the panel. Seven original and five augmented success flags change when responses are reversed. The table above uses source order only. The main comparison keeps only successes in both runs. [Sealed decisions](sealed.json) · [Scores and paired intervals](results.json).

## Does the improvement survive five initializations?

The [replication](replication.md) kept the route draws fixed. It reproduced both initial weight sets tensor by tensor and their original reached decisions byte for byte. Each further pair varies initialization and minibatch order. Columns compare original and augmented counts on the same test dialogues.

| Seed | Historically long, either route accepted under both orders | At least two actual interventions in both runs | All historical paths | Any SODA service contact |
|---|---:|---:|---:|---:|
| 731 | 71 → 84 | 18 → 21 | 1,256 → 1,278 | 2,727 → 3,238 |
| 732 | 60 → 67 | 11 → 13 | 1,260 → 1,244 | 1,712 → 1,915 |
| 733 | 44 → 51 | 13 → 13 | 1,261 → 1,267 | 2,124 → 2,483 |
| 734 | 78 → 90 | 22 → 21 | 1,322 → 1,316 | 3,381 → 3,458 |
| 735 | 72 → 80 | 20 → 23 | 1,256 → 1,246 | 2,908 → 2,549 |

The denominator remains all 1,254 historically long test dialogues. The mean gain is +0.75 points [0.45, 1.07]. With one actual intervention the means are 48.2 → 56.2, with two or more 16.8 → 18.2, +0.11 points [−0.05, 0.29]. Development goes from 73.2 to 81.2 overall on long paths and from 23 to 22.4 with two actual interventions. Of 11.4 wins per pair on test, 5.8 replace a stop at the first differing choice on a failing original path. For this diagnostic we inspect source order when it fails and the reversed order otherwise.

Historical completions across the full test panel average 1,271 → 1,270.2, −0.02 points [−0.20, 0.18]. Wrong proposals with source order average 353.4 → 341.4. On SODA, operation proposals fall from 530 to 446.8 but total contact rises from 2,570.4 to 2,728.6, +3.16 points [2.76, 3.57]. This panel measures exposure, with no service intent annotations. Intervals use 10,000 resamples of whole dialogues, keeping all five pairs together. They condition on these models. All panels have been inspected before. [Repeated fits](replication-fit.json) · [Replays](repeated-sealed.json) · [Results](replication.json).

## Does order affect the interpretation?

A [post hoc control](order.md) prescribes both orders of the same independent questions immediately before a read-only call. The agent receives the same words. The checker can supply questions outside the current menu. Numbers below count test dialogues with 520 eligible in total.

| At the final decision | Recorded order | Reversed | Both | At least one |
|---|---:|---:|---:|---:|
| Exact method nominated | 501 | 498 | 485 | 514 |
| Every value represented for its role | 186 | 185 | 175 | 196 |
| Exact argument map proposed | 115 | 116 | 82 | 149 |
| Original policy selects the right call | 106 | 110 | 73 | 143 |

The assignments change in 157 of 485 cases with both nominations. Restricting to scripts the agent could actually offer gives 151 changes among 470 comparable assignments. On development the broader comparison gives 71 changes in 334. Pooling earlier grids adds just one case to the 186 in recorded order. The strongest bound here comes from missing values, including values expressed differently from the required form.

On the subset of 357 where one combined question fits, a forced combined turn raises exact proposals from 75 to 109 in recorded order. A forced turn can make a representation look useful even if a policy rarely reaches it. The [unassisted follow-up](../answer_frame/README.md) tests that distinction. [All order controls](order.json).

## Reproduction

Use the [parent setup](../matched_interventions/README.md#reproduction) and [the sibling dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/362923471255fd1af41792e99544a733c0899207/dataset/toolVSS). The checks below verify ledgers, reconstruct all scored traces and compare their digests with the sequential runs.

```bash
source experiments/independent_requests/env.sh
python "$SW/test_environment.py"
python "$SW/paths.py" --verify
python "$SW/assess_paths.py" --verify
python "$SW/repeat_scores.py" --verify
python "$SW/order_probe.py" --verify
```

For a rebuild use the original external parent features and weights. Training uses spaCy-direct and evaluation uses rVSS. The paired check assumes the original numerical environment.

```bash
source experiments/independent_requests/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$SW/paths.py"
env -u CUDA_VISIBLE_DEVICES python "$SW/learn_routes.py"
python "$SW/simulate.py"
python "$SW/assess_paths.py"
env -u CUDA_VISIBLE_DEVICES python "$SW/repeat_fit.py"
python "$SW/repeat_live.py"
python "$SW/repeat_scores.py"
python "$SW/order_probe.py"
```
