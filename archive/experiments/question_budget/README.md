We measured how training time, distinct demonstrations and the evaluator affect toolVSS on held dialogues.<br>
Longer training increased imitation from 52.8% to 68.5% of 17,481 training requests. Verified first reads fell from 31.83% to 31.16% on 4,201 test dialogues.<br>
Keep the deployed candidate unchanged. See the [proposed next decision](../../PLAN.md).

# What the dialogue recordings can establish

[Optimization protocol](protocol.md) · [Volume protocol](volume.md) · [Outcomes and paired intervals](results.json) · [Training matches](training-fit.json) · [Published dialogue records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/d24b64f2a4001681e7cbc880d0d39f0c8ec80243/dataset/toolVSS/DISCOURSE.md#question-training-and-the-limits-of-dialogue-replay)

## Can toolVSS obtain information for itself?

An evaluator supplies a user turn after the policy asks for the recorded fields. In the flexible replay it can also consume independent complete replies in a different order or together. A reply is used at most once. Exact first operations have to succeed both in original and reversed order within each grouped reply. A different question can still be appropriate even if its answer is unavailable.

Of 4,201 test histories, 1,254 have at least two interventions before the first call. Only 299 both meet the necessary protocol conditions and require more than one reply even with grouping. The first call must be a read, all preceding requests must be plain with at most three fields, and one combined independent request must be insufficient. This is a retrospective diagnostic. It does not guarantee that all required actions were offered.

| First action on these histories | Development / 172 | Test / 299 |
|---|---:|---:|
| Reply available | 21 | 35 |
| Asks only for fields later requested on that service, no supported reply | 126 | 137 |
| Mix of recorded and other fields | 20 | 29 |
| Different service | 3 | 61 |
| Stop | 2 | 37 |

The [opening audit](opening_support.py) uses future field names only after the decision for grading. Matching names cannot certify timing, dependencies or usefulness. On test 32 of 299 obtain at least two replies in both orders. Eight finish the first read, one makes a wrong read, 228 encounter an unsupported question and 62 stop without another failure. This leaves much of the outcome unidentified.

Across all 4,201 histories the usual policy has 1,253 exact first calls on the historical route and another 84 under the simulator assumption. This difference comes entirely from the evaluator. There are 200 wrong or premature reads, 1,305 unresolved questions and 1,359 remaining stops, counting errors first. Only eight of the 1,337 successes require at least two actual questions in both orders.

## How much training helped

The 172,994-parameter request scorer sees 49,765 positions per pass, including 16,142 fixed social openings. The [other components](../question_sources/README.md) are frozen. Each additional epoch uses the same training pool. The volume comparison repeats examples within each service label class to keep 2,340 updates and the same total exposure counts. The 12-pass networks match all three previous starts tensor for tensor. Results use averaged choice probabilities. The range gives separate outcomes from seeds 731, 732 and 733.

| SGD dialogues | Passes | Training request match | Dev first reads / 2,482 | Test first reads / 4,201 | Test range | Wrong test reads | Activations / 5,000 social openings |
|---|---:|---:|---:|---:|---:|---:|---:|
| 16,142 | 3 | 51.2% | 932 | 1,338 | 1,330–1,357 | 215 | 128 |
| 16,142 | 12 | 52.8% | 905 | 1,337 | 1,326–1,358 | 200 | 109 |
| 16,142 | 48 | 68.5% | 889 | 1,309 | 1,274–1,302 | 185 | 112 |
| 4,035 | 12 | 62.0% | 888 | 1,330 | 1,302–1,332 | 201 | 89 |
| 8,071 | 12 | 56.0% | 899 | 1,330 | 1,320–1,330 | 189 | 88 |

On test, 48 versus 12 passes changed completion by −28 dialogues [−47, −9]. Full versus half changed it by +7 [−6, 20]. The 95% intervals use 10,000 paired dialogue resamples and condition on fitted weights. The same held panels have been inspected before. These runs test imitation by the question scorer. The upstream models still use the original training pool. The sufficiency of data for the whole system, the impact of larger datasets, and the reviewer's proposed tenfold training of the separate read selector remain open.

## Entire operation sequences with supplied historical user turns

Both original policies receive recorded user messages and no system speech. They stop at the first mismatch. Neither chooses questions, so alternative dialogue routes cannot be estimated from these traces. A missed call indicates that the rest of the path is unknown. No service was contacted.

| Test measure | Original | Packaged reads |
|---|---:|---:|
| All calls exact / 4,201 | 160 | 242 |
| First wrong or extra proposal | 839 | 602 |
| Omitted call, subsequent outcome unknown | 3,202 | 3,357 |
| Wrong proposals differing only in missing optional fields | 233 | 183 |
| Wrong proposals differing only in extra optional fields | 21 | 21 |
| Complete on read-only tasks / 880 | 160 | 242 |
| Complete on a single read / 434 | 140 | 194 |
| Complete on multiple reads / 446 | 20 | 48 |

The package cannot complete 3,321 test dialogues requiring a write. That ceiling concerns the full sequence. Only 514 require a write as the first operation. An optional field can still affect the answer. We retain exact arguments. On development the package completed 136 of 568 read-only histories versus 77. The [audit](call_limits.py) checks the archived baseline and replays the packaged actor against its published outcomes.

## Reproduction

With the [parent setup](../question_sources/README.md) and sibling dataset, verify the stored dialogue outcomes and regenerate the statistics without training.

~~~bash
source experiments/question_budget/env.sh
python "$Z/score_budget.py" --verify
~~~

Full reproduction uses the parent caches and external research checkpoints. Fresh training can change numeric fingerprints.

~~~bash
source experiments/question_budget/env.sh
env -u CUDA_VISIBLE_DEVICES python "$Z/train_budget.py"
env -u CUDA_VISIBLE_DEVICES python "$Z/train_volume.py"
env -u CUDA_VISIBLE_DEVICES python "$Z/training_fit.py"
python "$Z/replay_budget.py"
python "$Z/replay_volume.py"
python "$Z/replay_starts.py"
python "$Z/call_limits.py"
python "$Z/opening_support.py"
python "$Z/score_budget.py"
~~~
