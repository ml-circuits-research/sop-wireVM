# Forecasting the information a dialogue will request

We trained toolVSS to anticipate the first service method and the set of fields requested on the way there.
On 1,254 longer test paths the joint forecast improved from 425 to 586, yet both policies reproduced the same nine paths through the first call.
Keep the previous offline policy. The longer forecast did not improve navigation.

## What is observable?

From the opening user message, form a [local graph](../../wirevm/tools/remaining_questions.py) of the nominated contracts, fields and available actions. A question can serve multiple methods. Edges say which methods it supports and which fields it requests. Identities determine edges. A method forecast and a set of field probabilities give each action twelve additional features, including how much predicted information would remain outside that request. The policy chooses a concrete action and the graph is recalculated at each reached step.

The [protocol](protocol.md) fixes the primary comparison. Both policies share a forecast of the destination service and method. The immediate variant learns which fields the very next action requests. The longer variant learns the union of fields requested through the first operation. These are demonstrated questions. They can omit useful fields and include optional ones. The forecast gives no argument values, ordering, user agreement or assurance of an executable call. The prior is the [original policy with intervention memory](../matched_interventions/README.md). The replacement control runs the longer policy with the immediate field forecast.

Only an exact recorded request or confirmation releases the next recorded user message. A confirmation must match the complete draft. The test ends at the first operation, divergence or stop. Other questions leave the user's reaction unknown. No external service runs. This evaluates a prefix of a conversation. It gives no direct estimate of overall chat quality.

## Main result

| Paths through the first operation | Prior | Immediate | Longer | Replacement |
|---|---:|---:|---:|---:|
| Development, two or more interventions / 769 | 12 | 10 | 12 | 11 |
| Test, two or more interventions / 1,254 | 9 | 9 | 9 | 7 |
| Test, first intervention matched on those paths | 111 | 114 | 111 | 111 |
| Development, one or more interventions / 1,884 | 373 | 395 | 395 | 393 |
| Test, one or more interventions / 3,013 | 689 | 690 | 678 | 668 |
| Development, all / 2,482 | 704 | 729 | 733 | 732 |
| Development, wrong calls | 170 | 143 | 141 | 140 |
| Test, all / 4,201 | 1,256 | 1,241 | 1,234 | 1,231 |
| Test, wrong calls | 317 | 255 | 268 | 269 |
| Test, interventions with unknown continuation | 1,498 | 1,645 | 1,575 | 1,524 |
| Test, stopped | 1,130 | 1,060 | 1,124 | 1,177 |
| Test, exact paths on unseen services | 429 | 404 | 403 | 400 |
| SODA, any first action / 5,000 | 2,727 | 2,109 | 2,211 | 2,074 |
| SODA, immediate operation / 5,000 | 669 | 332 | 561 | 563 |

The last two rows measure exposure on isolated social messages. They have no service reference. All four test policies proposed zero wrong transactions on reached prefixes. The immediate policy proposed one on development. Early divergence limits exposure.

For longer versus immediate on longer paths, development gains three and loses one, +0.26 percentage points with a paired 95% interval of [−0.26, +0.78]. Zero discordant pairs on test gives a degenerate empirical interval. That cannot establish equivalence. On all test paths with interventions the longer view gains five and loses seventeen, −0.40 points [−0.70, −0.10]. Compared with the prior across all test dialogues, the longer policy reduces wrong calls by 49 but also completes 22 fewer paths. The intervals use 10,000 paired dialogue resamples with one training seed. These panels have been examined before.

## What improved?

At the opening both field forecasts are scored against the full future set. This auxiliary metric favors the model trained for that target. The shared method predictor gets 848 of 1,254 longer test destinations right. In 91 the method is outside the nominations. An outside prediction never counts as an exact method.

| Exact method and full field set | Immediate | Longer | Difference in points, 95% interval |
|---|---:|---:|---:|
| Development, longer paths / 769 | 426 | 533 | +13.91 [11.31, 16.52] |
| Test, longer paths / 1,254 | 425 | 586 | +12.84 [10.93, 14.75] |
| Test, any recorded field request / 2,963 | 1,466 | 1,669 | +6.85 [5.87, 7.83] |

Excluding 14 longer test paths without a request gives 417 and 579 of 1,240. On all test openings with requests, 291 of 5,886 requested fields are outside the graph. Field recall rises from 3,033/5,886 to 3,952/5,886 while precision falls from 3,033/3,496 to 3,952/4,967. On longer paths the two policies actually issue 1,030 and 988 opening requests. Respectively 645 and 606 contain only fields in the recorded union, including 345 and 309 asking for the entire union.

## Where does the forecast stop helping?

[Retrospective diagnosis](bottleneck.json) of the 586 correct joint forecasts on longer test paths gives two distinct limits.

* Only 85 recorded paths are available in full, even with perfect choices among the original actions. In the other 501 the first missing action is the exact operation in 288 cases, the complete draft in 118, a question with examples in 76 and another request in 19. This is a limit of the current menu and recorded order.
* Of the 85, the policy matches the first action in 11 and completes eight. Supplying the recorded first action raises that to 54. Supplying all preceding actions raises it to 71. These are assisted controls on a selected subset. Across all 586, 79 match the first action and 239 ask for the first set plus fields requested later. The latter 239 include 38 of the 85 available paths. We cannot infer how the user would answer a combined question.

The ninth completion occurred despite an imperfect opening forecast. Neither the improved forecast nor the assisted controls justify deployment. The missing evidence is what happens after an agent chooses a different, possibly useful intervention.

## Reproduction

Use the [parent setup](../matched_interventions/README.md#reproduction) and the [sibling data at a9094f07](https://github.com/ml-circuits-research/sop-llm-dataset/tree/a9094f0736ba9ef0eefe35af730f55f65f9da358/dataset/toolVSS). The following checks recompute the scores from published records against the [live replay digests](sealed.json).

```bash
source experiments/remaining_questions/env.sh
python "$GO/forecast_inputs.py" --verify
python "$GO/assess_outlook.py" --verify
python "$GO/bottleneck.py" --verify
```

For a full rebuild, prepare the parent caches and weights first. The reader is spaCy-direct for training and rVSS for evaluation. The [training inputs](training.json) cover 34,103 positions in 16,142 dialogues. Parent features were checked byte for byte. Current and future masks differ in 6,256 positions. Only recorded system actions and calls supply the new labels. The two dialogue folds receive forecasts fitted on the opposite fold. Evaluation uses forecasters refitted on all training dialogues. Training used a GB10, seed 731 and 12 passes. The shared method network has 21,570 parameters, each field predictor 25,218 and each new action policy 25,986. The [fit record](fit.json) includes losses and hashes. Experimental weights remain in external storage.

```bash
source experiments/remaining_questions/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$GO/forecast_inputs.py"
env -u CUDA_VISIBLE_DEVICES python "$GO/learn_outlook.py"
python "$GO/run_outlook.py"
python "$GO/assess_outlook.py"
python "$GO/bottleneck.py"
```

[All outcomes and paired intervals](results.json) · [Post hoc checks](bottleneck.py) · [Tests](../../tests/test_remaining_questions.py)
