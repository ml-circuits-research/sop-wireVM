# Repeated references to Boolean fields in toolVSS

The rule comes from `overlay/wirevm/tools/labyrinth/weak_labels.py` in the [side study](../../side-experiments/labyrinthVSS.zip). It affects training targets only. The model, user input, calibration, visible data, source checks and rendering are unchanged. The original combined policy remains the default in this comparison.

Require an undisclosed field with one common value of true or false in all compatible rows. Take terms of at least three characters occurring in the public identifier or description of only that field in its service and in at most max(2, 6% of all training field descriptions) across services. The training question and reply must each contain such a term for that field. Different terms are allowed. Add the field identity to the set from literal evidence. Never infer the truth value from its repetition.

The [broader echo test](echo.md) preceded access to the archive. It included all types and omitted the global frequency and minimum length filters. Both comparisons use the same control. The joint difference between these rules cannot be attributed to any one filter.

## What the archived code actually did

The [archive](../../side-experiments/labyrinthVSS.zip) has SHA-256 `95cec5993311f5929da2696c6deff77748a09baf5d524b24c7f0356893ab18cf`. All 58 manifest entries verified. We ran the unmodified scripts on the specified host revision `fcdbc2e9` in an isolated checkout. Only that checkout received the optional registration patch. All 30 side-study and six host effects tests then passed. Without registration eight of the side tests depend on a missing chat strategy. The scripts for auditing labels, the clarification diagnostic and both simulator summaries reproduced the archived JSON content.

The diagnostic that can see the following reply confirmed 381 omitted fields in development, 224 of them Boolean. For multiple requests, the exact set of labels improved from 200 to 264 of 412 and from 310 to 408 of 681. This diagnostic has access to evidence unavailable to a predictor. In the actual paired training, only training targets changed. The same disjoint support dialogues built the original profiles. Both prediction sets were sealed before reading evaluation references.

The restricted rule changed 1,813 training observations and added 1,869 labels. The original model matched the existing checkpoint byte for byte. The [implementation here](../../wirevm/tools/effects.py) gave the exact same training matrix and 616,897-byte compressed model as the archive's trainer. Their SHA-256 digests are `0204894a0c8ae5a88866a86b1e8734df44aab0ccd4f1438104237078d37e50f2` and `5f93bfda27eeb51624ffa8461b09bbdc033b1797ca049307bd6bc90b6718304c`. Replaying one message at a time reproduced all selections and delivery decisions on 3,897 and 6,529 turns respectively. Generated files and raw ledgers from the kit stay outside Git.

| Paired outcome at the original initialization | Development, original → Boolean | Test, original → Boolean |
|---|---:|---:|
| Correct verified replies to multiple requests | 127 → 143 of 412 | 192 → 208 of 681 |
| All correct verified replies | 468 → 509 of 1,007 | 750 → 779 of 1,663 |
| Wrong verified replies | 98 → 103 | 169 → 185 |
| Unsolicited deliveries | 156 → 187 of 2,890 | 277 → 284 of 4,866 |
| Correct complete values before rendering | 622 → 683 | 990 → 1,040 |
| Proposals blocked at a text check | 212 → 208 | 349 → 343 |
| Correct verified replies on unseen schemas | 78 → 83 of 397 | 552 → 550 of 1,132 |

On the multiple-goal requests the paired changes were +3.88 percentage points [1.72, 6.18] and +2.35 [0.73, 4.02]. On all requests they were +4.07 [2.47, 5.71] and +1.74 [0.54, 3.00]. The change in unsolicited deliveries was +1.07 [0.38, 1.77] and +0.14 [−0.35, 0.64]. The changes on unseen schemas include zero in both intervals. All intervals use the original paired bootstrap, and both population splits had been examined. See the [independent seed check](repeats.md).

## Does this justify a separate labyrinthVSS strategy?

Keep a single toolVSS implementation. In the kit, `labyrinthvss.py` delegates to a social policy or an externally supplied task. The social evaluation predicts a response to the **recorded** intervention even when the policy proposed a different one. This measures conditional prediction. It cannot establish that taking a different action would improve the conversation. The archived social audit has 295 fixed operators and only 27 with a variable. Three strings account for 21,981 of 56,840 proposals. We inspected these figures without retraining the social model.

We reproduced the executable simulator. All four policies delivered 48 verified answers in eight calls and 96 in sixteen. The difference between 84 and 92 successful episodes at eight calls arose from justified abstentions. At sixteen calls the learned strategy used 1,164 calls compared with 1,208 for the simple contract sweep, with 72 questions each. The panel reuses twelve scenario designs with twelve variations each. The task goals are supplied.

The clarification idea is useful. Assign value to a question by how it partitions the remaining possibilities for the unresolved goals. The idealized 19 of 38 recoveries in `bridge_audit.py` assume a correct goal set, a perfect response, every auxiliary field being public and no rendering loss. The current adapter also has a reproducible scope bug. `effects_bridge.py` appends the chosen value to any previous restrictions on that field. The host combines alternatives within one field by union. With x in {0,1}, rows (0,a) and (1,b), selecting 0 still admits both rows. Restricting x to the singleton {0} yields a. We did not install this adapter in the main project.

A distinct planner needs to infer an objective from dialogue and use predictions to reach it through actual choices. A useful falsification would hold the final turn and menu fixed, change a previous constraint and reverse which of two equally informative observations can reach an exit in budget. An independent checker must accept any supported solution satisfying every active constraint. Compare against a direct policy and a planner with the predictions reassigned to other moves. Such a result is still missing.

## Reproduction

Use the host environment and source archive from the [main report](README.md). For the archived comparison copy the kit overlay to a detached checkout of the specified host revision alongside the same data and sibling repos. Open that checkout and run the first block. The result directory must be fresh. Only the chat integration tests require the optional patch in that isolated checkout.

~~~bash
source experiments/effects/env.sh
export RUN=../external-data/wirevm/labirint-verificare/echo-boolean
CUDA_VISIBLE_DEVICES=0 python -B -m experiments.labyrinth_vss.train_toolvss_echo --out-dir "$RUN"
~~~

From the current checkout, the following commands train the optional label variant and test the live path against the isolated results. No public model setting changes.

~~~bash
source experiments/effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$P/echo.py" train --boolean
python "$P/live.py" --arm boolean --check --archive "$RUN"
~~~
