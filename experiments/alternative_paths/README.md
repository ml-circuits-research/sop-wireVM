We trained toolVSS to predict the requested method and the evidence for its arguments separately, with one or two permitted assignments.<br>
The compressed read-only package finished 242 versus 191 test paths, including 48 versus 28 with several calls, and made 602 versus 721 first wrong reads.<br>
Keep it for offline read-only research. A second assignment gave no clear advantage. The demo and general policy remain unchanged.

# Conditional decisions over supported operations

[Protocol](protocol.md) · [Eligibility bound](ceiling.json) · [Training labels](targets.json) · [Fit report](fit.json) · [Frozen predictions](frozen.json) · [Paired results](results.json) · [Published records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/d5bd5452444f7764beb9c629f1b36bdaf05efa17/dataset/toolVSS/DISCOURSE.md#conditional-decisions-on-observed-histories)

## Runnable read-only policy

[Packaging decision](packaging.md) · [Archive](../../models/toolVSS/conditional-reads.npz) · [Runtime](../../wirevm/tools/conditional_reads.py) · [Results and digest](package.json)

The three individual Both fits had test completion counts of 262, 221 and 232. Their first wrong reads were 833, 567 and 696. The first fit misses the cost criterion on its own. After seeing this variation we fixed one packaging check using all three with equal weight and no new fitting. The following figures come from running that file incrementally. They differ from averaging the outcomes of three separately run policies. The controls are the previous priced policy, run on identical paths.

| Hidden operation history | Dev previous | Dev package | Test previous | Test package | Test change, paired 95% interval |
|---|---:|---:|---:|---:|---:|
| Complete | 105 | 136 | 191 | 242 | +51 [32, 70] |
| Of these, several calls | 21 | 46 | 28 | 48 | +20 [11, 30] |
| Of these, unseen first service | 13 | 22 | 100 | 134 | +34 [18, 51] |
| Exact calls before failure | 1,492 | 1,897 | 1,906 | 2,316 | +410 [349, 471] |
| First wrong read | 593 | 418 | 721 | 602 | −119 [−170, −69] |
| First missed operation | 1,784 | 1,928 | 3,289 | 3,357 | +68 [15, 120] |
| Complete minus wrong reads | −488 | −282 | −530 | −360 | +170 [114, 225] |

The 5,000 isolated social messages elicited 14 proposals versus 82, a difference of −68 [−86, −51]. The archive passed the separate packaging rule. This is a check on previously inspected panels. There is no fresh estimate for an unseen sample. The policy still misses most dialogues. It finishes 242 of the 880 test dialogues without required transactions and necessarily misses the remaining 3,321 that require them. The recorded users can be responding to system questions that were never generated.

The 1,156,620-byte compressed NumPy archive contains three selectors with parameters stored in binary16, normalization buffers and the frozen argument scorer in binary32, the learned phrase and usage tables and the shared name table. It requires the existing upstream policy, schema and syntax reader. On load the tensors become binary32. The policy averages final action probabilities including wait and unavailable before applying the existing read price. It cannot execute an operation. The learned tables derive from the [SGD training data with attribution and CC BY-SA 4.0 terms](https://github.com/ml-circuits-research/sop-llm-dataset/blob/d5bd5452444f7764beb9c629f1b36bdaf05efa17/dataset/toolVSS/DISCOURSE.md).

~~~python
from wirevm.tools.conditional_reads import ConditionalReads

# parent is the existing ContractPolicy, read returns a soplang-nlu reading for one text.
actor = ConditionalReads.load("models/toolVSS/conditional-reads.npz", parent, read)
proposal = actor.propose(history)
~~~

A prefix ends with a user observation. For a user append `(text, reading, None)`. Between two user observations append `("", None, operation)` with either a previously earned operation or None. The return value is a supported nontransactional decision or None. A decision carries the contract, selected arguments and their sources. Nothing is sent to a service. See [one complete integration](package_reads.py) for the replay adapter.

## Controlled comparison

Counts below are means over three fits for each new policy. The previous priced policy uses original assignments. Fixed uses the same selector with the revised assignments of the first argument fit. Single and both are trained to distinguish the requested method from the proposed arguments. Only both may choose a distinct original assignment. All four read-only policies defer every transaction. A complete path matches through the end. Wrong reads and omissions count the first failure of each path.

| Hidden history, priced reads | Previous | Fixed | Single | Both |
|---|---:|---:|---:|---:|
| Development complete, 2,482 paths | 105 | 110 | 130.3 | 135 |
| Development with several calls | 21 | 27 | 42.7 | 46.3 |
| Development first wrong reads | 593 | 655 | 454.3 | 477.7 |
| Development first missed calls | 1,784 | 1,717 | 1,897.3 | 1,869.3 |
| Test complete, 4,201 paths | 191 | 227 | 249 | 238.3 |
| Test with several calls | 28 | 34 | 51.7 | 50 |
| Test opening on unseen services | 100 | 125 | 140.7 | 132.3 |
| Test correct calls before failure | 1,906 | 2,116 | 2,311.3 | 2,286.7 |
| Test first wrong reads | 721 | 890 | 696 | 698.7 |
| Test first missed calls | 3,289 | 3,084 | 3,256 | 3,264 |
| Proposals on 5,000 SODA messages | 82 | 84 | 28.7 | 34.7 |

The [primary comparison](protocol.md) passes the stated decision rule. Both versus previous gains 30 [17, 43.3] development and 47.3 [29.7, 65] test paths. The gain in completions minus wrong reads is 145.3 [102.3, 188.7] and 69.7 [19.7, 120.3]. The test difference in wrong reads alone is −22.3 [−68.0, 24.3]. A reduction in test read errors alone is uncertain. No transaction proposals are possible here. Only 568 development and 880 test dialogues can be completed entirely with reads.

**Retaining a second assignment has no demonstrated benefit.** Comparing both against single, development completions increase by 4.7 [−0.7, 10.0] but test completions decrease by 10.7 [−18.7, −3.0]. On reached test paths the distinct original version itself accounts for an average of only 5.7 correct reads and 7.3 errors. The change also affects training and the distribution of decision probabilities. The observed difference cannot all be attributed to direct replacement of one assignment by another.

**Better evidence for the decision matters.** With the revised assignment held fixed, single versus fixed gains 20.3 [9.3, 31.7] development and 22.0 [6.0, 37.7] test paths. It makes 200.7 and 194 fewer wrong reads. This isolates the new policy as a whole. It does not show how much of the gain came from the conditional loss, the user point or the new confidence features separately.

## Failure analysis

On test, the previous priced selector's 721 wrong reads split into 128 premature reads, 162 wrong methods and 431 wrong arguments on the right method. With both the corresponding counts are 169.3, 193 and 336.3. With single they are 179.7, 202 and 314.3. Better argument handling hides an increase in timing and method errors. More paths reaching later steps also changes the population at risk.

Allowing every proposal in simulation measures a different task. Relative to the earlier combination, both increases completed hidden paths from 112 to 201 on development and 225 to 334 on test, including an increase from 33 to 86.7 test paths with multiple calls. Test first wrong reads fall from 983 to 908.3 and first wrong transaction proposals from 69 to 50.3. On development wrong reads fall from 752 to 581.3 but wrong transactions rise from 37 to 38.7. Keep this variant out of use.

Of the earlier 43 premature transaction proposals on test, both waits correctly at 40.7 and fails earlier at 2.3. None recur at that step. Two new premature transactions occur on other paths. The rest of the 50.3 wrong transactions occur when an operation was due. There is no guarantee of user authorization. On SODA the unrestricted policies make 176, 180, 45.7 and 70.3 proposals respectively in the same column order as above, with no transaction proposals.

## Visible recorded history

| Measure | Dev previous | Dev single | Dev both | Test previous | Test single | Test both |
|---|---:|---:|---:|---:|---:|---:|
| Read-only local exact | 280 | 532.7 | 543.7 | 215 | 552.3 | 556.3 |
| Read-only local wrong | 182 | 167.7 | 185.7 | 301 | 368.7 | 376.7 |
| Read-only exact local sequences | 45 | 65.7 | 72 | 44 | 91.3 | 90.7 |
| Read-only complete | 106 | 125.7 | 127.3 | 209 | 268.7 | 276.3 |
| Unrestricted local exact | 1,305 | 1,303.3 | 1,356.3 | 1,349 | 1,291 | 1,411.3 |
| Unrestricted local wrong | 634 | 378 | 426 | 1,345 | 688 | 727.3 |
| Unrestricted exact local sequences | 432 | 376.7 | 407 | 402 | 348 | 382.3 |
| Unrestricted complete | 260 | 375 | 398 | 436 | 476 | 510.3 |

Local read errors increased on visible test prefixes. Even the unrestricted result remains below the general policy's 545 completions on visible test histories. The [independent replay](replay.json) checked 129,466 first-seed decisions through first divergence, counting repeated visits across policies and variants. It agreed with the sealed choices at every reached position.

## What the actor sees

Each available method has a set of supported arguments from the original interpreter and another from the [relative scorer](../operation_changes/README.md). If both are complete and identical, the revised assignment represents them once. Incomplete assignments cannot be proposed. The [prior upper bound](ceiling.json) averages over three earlier argument fits. The new comparison fixes the first fit, seed 731, for both variants. Both variants see the same 70 original menu features, 21 additional features on assignment confidence, agreement and source, and a current-user syntax point with 1,024 identity coordinates and 1,024 bound coordinates. An earlier observation affects the current menu through the dialogue interpreter. No future utterance or recorded system text enters the primary decision.

The [conditional actor](../../wirevm/tools/conditional_action.py) estimates the probability of the requested method even when no complete arguments are possible. It may also predict waiting or a method outside the menu. Given each method, a second distribution assigns probability to supported argument versions and to neither version being correct. For any concrete proposal the two probabilities multiply. The mass assigned to an unavailable operation is the probability of a missing method plus the summed probability of each offered method with no correct assignment. Duplicate versions never compete. Tested decisions use the most likely outcome. Ties defer. The read-only policy suppresses transactions and requires twice the top read probability minus one to exceed the estimated probability of a wait. This is the [same provisional local price](../request_on_path/risk.md).

The **single** model permits the revised assignment. **Both** also permits a distinct original assignment. The comparison changes only the mask and the corresponding conditional training target. Both variants see evidence about agreement. The **fixed** reference uses that same revised assignment with the previous selector. The **previous** reference uses original assignments with that selector. Comparing single to fixed changes training targets, model structure and the evidence that reaches the selector together. The isolated test of retaining alternatives is both versus single.

## Supervision and limits

All 164,982 positions from 16,142 SGD training dialogues remained in their original order within dialogues. [Targets](targets.json) come directly from the logged service calls, with no new human supervision or language model. Of 50,623 required operations, 2,870 lack a nominated method. Another 18,778 have the right method with neither assignment correct. The revised assignment matches 28,640, including identical assignments. Only 335 further calls train the policy to recover the original version. The other 114,359 positions supply a wait label. The archive states which action occurred. Nothing establishes that every other possible action would be unreasonable.

Training predictions of the argument model come from [two fits](folds.json) on opposite dialogue halves. Its features still depend on previously trained parent components and expression tables. Those parents are partially cross-fitted. This design prevents direct reuse of an argument target by its own predictor but cannot exclude indirect dependence through the earlier training pipeline. As before, training uses spaCy-direct while evaluation uses rVSS with early name interpretation. [Six GPU fits](fit.json) share the data, example orders and initial weights within each pair. Each uses 180,902 parameters and 3,876 updates in 12 passes, taking 21.6–32.8 seconds once inputs were cached. Compressed weights are 679 kB per selector excluding the argument scorer, expression table and parent runtime.

All hidden policies receive a result only on exact agreement with the logged call and stop on the first mismatch. The scripted user may still answer an unasked question. Visible history and local decisions are separate diagnostics. The SODA panel contains 5,000 isolated social utterances. No external operations were performed. The intervals resample dialogues 10,000 times after averaging per-dialogue effects across paired seeds. Held splits have been seen in earlier work. The intervals do not account for repeated use of the panels.

## Verification

Run from the repository root with the sibling dataset checkout. These commands reconstruct the upper bound, check the training labels against the parent records, and recompute the outcome statistics.

~~~bash
source experiments/alternative_paths/env.sh
python "$L/ceiling.py"
python "$L/train_labels.py" --verify
python "$L/score_paths.py" --verify
python "$L/package_reads.py" --verify
~~~

For a rebuild use the [previous argument and upstream caches](../operation_changes/README.md#reproduction) and a fresh external alternative-paths directory. The held inputs are generated independently of the selector fits. No hidden or visible outcome labels are consulted when freezing choices. Regenerated weights and files can have different digests across machines.

~~~bash
source experiments/alternative_paths/env.sh
env -u CUDA_VISIBLE_DEVICES python "$L/fold_arguments.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$L/prepare_choices.py"
python "$L/train_labels.py"
python "$L/held_choices.py"
env -u CUDA_VISIBLE_DEVICES python "$L/learn_choices.py"
python "$L/seal_actions.py"
python "$L/score_paths.py"
python "$L/replay_paths.py"
python "$L/package_reads.py"
~~~

The final suite passed 363 tests. The reader check matched all 990 fixture readings. The published training, evaluation, archive and cost ledgers were verified from their sibling dataset manifests.
