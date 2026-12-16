We trained the selector to anticipate whether the next message would make an exact operation available.<br>
Against the same recurrent model, this reduced test mistakes by 48.7 and also lost 15.3 complete paths. A simple position count gave a better test forecast.<br>
Keep the previous policy. A gain in ranking at fixed volume failed to transfer to independent decisions in a live sequence.

# Can anticipating the next observation improve navigation?

[Main protocol](protocol.md) · [First errors](barrier.json) · [Model](../../wirevm/tools/operation_forecast.py) · [Fits](fit.json) · [Frozen decisions](frozen.json) · [Results](results.json) · [Online replay](replay.json) · [Decision records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/84d6122866c29d4518c3ff340f403ee9d79687f0/dataset/toolVSS/DISCOURSE.md#anticipating-changes-in-available-operations)

## What the agent was missing

We joined two frozen ledgers, [first mismatches](../request_on_path/scope.json) and [observable arguments](../combined_evidence/visibility.md). Of 3,321 test dialogues requiring at least one transaction, the priced selector first failed on 1,136 missing transactions and 2,185 missed or incorrect reads. In 121 of those 2,185, no call was due and in eight a transaction was due. The other 2,056 were read opportunities.

| First applicable evidence level for a due read | Test dialogues |
|---|---:|
| Exact call offered by at least one interpretation | 590 |
| All values under their respective roles, requiring a different assignment | 385 |
| Additional user, converted, prior call or stable result evidence | 174 |
| Other accessible state | 2 |
| Any preceding result row, possibly ambiguous | 24 |
| Public choices or declared defaults also allowed | 292 |
| Recorded system words also required | 26 |
| Method present, evidence still insufficient under these checks | 336 |
| Method absent from the shortlist | 227 |

The union includes the original and alternate readings. The tested selector receives only one assignment per method, using the alternate reading when applicable. Availability in the union is an upper bound. Presence in a result or public list does not identify which value the user meant. Absence under these checks cannot establish that the user omitted it.

## What changed

The previous selector consumes 25 features of a menu already constructed from history. The new fits use all 70 features, including evidence for the proposed arguments, plus the current user's existing [syntax point](../../wirevm/tools/destinations.py) with 1,024 lexical and 1,024 bound coordinates. For each turn, average and maximum pooling over actions and the user's point update a small GRU. A prior from the previous state over wait, unavailable and available contributes to the scores of the two global outcomes and each operation. Only an available operation can be proposed. The forecast is made from state through the preceding user observation, before the latest user point or menu. Service rows can affect the menu when it is built.

* **Current** resets this GRU every turn. Upstream proposal construction retains its history.
* **History** carries the state between observations.
* **Anticipation** also trains the prior to predict the class of the next decision from earlier observations. The label is derived automatically from agreement with the logged operation. An unavailable operation can indicate a binding failure.

We trained nine 262,086-parameter models from scratch on the NVIDIA GB10. Each saw 16,142 dialogues and 164,982 decisions per pass, including 114,359 waits, 29,072 required operations absent from the menu and 21,551 exact operations present. The 12 passes and 1,524 updates took 13.5–15.0 seconds per fit with cached features. Input preparation and replay are separate. Training used spaCy-direct, evaluation rVSS. The three seeds share initial weights and dialogue order within each comparison. Only comparisons among these three variants isolate new memory and the additional training objective. Changing the old selector to Current also changes the inputs, size and optimizer schedule.

## Full paths

All numbers for new models are means across three seeds. Development has 2,482 dialogues and test 4,201. A path stops at the first omission or incorrect proposal. An exact call must use every expected argument without extras. Only matching actions admit their historical result. The next user turn is still recorded, even when the system was silent. We never executed a transaction or contacted a service.

| Hidden speech, unrestricted proposals | Previous combined | Current | History | Anticipation |
|---|---:|---:|---:|---:|
| Development paths complete | 112 | 110.7 | 112.3 | 99.3 |
| Test paths complete | 225 | 205.7 | 211.0 | 195.7 |
| Test complete with multiple calls | 33 | 32.0 | 33.3 | 31.7 |
| Test correct calls before the first error | 2,138 | 1,977.7 | 1,943.7 | 1,869.3 |
| Test first wrong proposals | 1,052 | 671.0 | 570.3 | 521.7 |
| Of these, transactions | 69 | 14.3 | 14.7 | 5.0 |
| Test first omissions | 2,924 | 3,324.3 | 3,419.7 | 3,483.7 |
| Test complete with speech supplied separately | 436 | 343.0 | 334.7 | 222.7 |
| Proposals on 5,000 isolated social messages | 176 | 74.7 | 62.0 | 41.7 |

History versus Current gains 5.3 test completions [−6.0, 16.3] and avoids 100.7 wrong proposals [72.0, 130.3]. Anticipation versus History **loses** 15.3 test completions [6.0, 25.3] while avoiding 48.7 wrong proposals [25.0, 71.7]. Development also loses 13.0 completions [5.7, 20.7]. One unrestricted anticipation fit proposed a transaction on an isolated social message. The read-only variant always withholds these proposals.

| Hidden speech, priced reads only | Previous priced | Current | History | Anticipation |
|---|---:|---:|---:|---:|
| Development complete | 105 | 95.7 | 96.3 | 85.0 |
| Test complete | 191 | 169.0 | 172.3 | 169.0 |
| Test complete with multiple calls | 28 | 30.0 | 29.0 | 29.3 |
| Test first wrong reads | 721 | 511.0 | 445.0 | 401.0 |
| Test first omissions | 3,289 | 3,521.0 | 3,583.7 | 3,631.0 |
| Test complete with speech supplied separately | 209 | 183.3 | 189.3 | 173.3 |
| Proposals on 5,000 isolated social messages | 82 | 25.7 | 27.3 | 16.0 |

The [research rule](../request_on_path/risk.md) requires more completions as well as improved net value and no increase in wrong transactional proposals in both populations. A higher net value from greater silence alone cannot pass. None of the new policies qualifies. The uncertainty intervals use 10,000 paired dialogue bootstrap draws after averaging the seeds within a dialogue. They condition on the fitted models. The panels were previously inspected.

## Is the forecast informative?

On all recorded prefixes with system speech hidden, including those beyond a first mismatch, lower mean negative log probability is better. The [position check](equal.md) was added after scoring. It counts training outcomes by whether a previous operation exists and how many messages have elapsed since the last operation or opening. The previous action is observed by this count. The neural prior has to infer it from the previous user step's evidence. This is a useful operational comparison with unequal information.

| Predictor before the user message, three outcomes | Development | Test |
|---|---:|---:|
| Training frequency | 0.838 | 0.825 |
| Position only | 0.735 | 0.731 |
| Anticipation | 0.682 | 0.765 |

The neural forecast beats marginal frequencies on both panels. Its gain over position alone fails to transfer to test. After the message, mean test loss on the full decision is 0.488 for the previous policy, 0.439 for Current, 0.499 for History and 0.497 for Anticipation. The unconstrained prior logits in Current and History were never trained as stand-alone forecasts. This experiment does not rule out anticipating a change in a specific argument or in the result of an actual action.

## Does better ordering lead to better actions?

[Fixed-volume design](equal.md) · [Results](equal.json) · [Transfer design](online.md) · [Training calibration](calibration.json) · [Online comparison](online.json) · [Replay](transfer-replay.json)

At each recorded prefix, rank the best complete read by its probability. Give all policies the previous priced selector's volume of opportunities. This comparison has access to the entire panel of scores. It cannot be run as an online policy.

| Exact reads at equal volume | Previous ranked | Current | History | Anticipation |
|---|---:|---:|---:|---:|
| Development, 3,011 reads | 2,102 | 2,251.7 | 2,250.7 | 2,250.3 |
| Test, 3,777 reads | 2,531 | 2,726.3 | 2,709.7 | 2,727.0 |
| Of 3,777 attempts, no operation due | 265 | 330.3 | 299.0 | 317.0 |

Current gains 195.3 exact reads [141.3, 249.7] relative to the previous ranking on test. Anticipation gains 17.3 [−12.3, 47.3] relative to History. These intervals condition on the fixed selections. The ordered lists and the per-message decision rule are different. In particular, the old per-message rule makes 2,546 exact reads on those 3,777 attempts, versus 2,531 after ranking.

For a single transfer check, learn a probability cutoff on training only. The previous policy made 17,238 reads there. Each seed learned the cutoff from scores on the opposite dialogue half. Cutoffs ranged from 0.540 to 0.647. The full-data reset models used these unchanged. On all archived hidden prefixes, mean test volume fell to 3,446 and exact reads rose slightly to 2,581. On actual reached paths, completions **fell** to 164.7 from 191, a difference of −26.3 [−41.7, −11.0]. Development fell to 90.3 from 105. Stop this line. Neither tuning on held scores nor selecting the best observed seed is justified.

## Reproduction

From the repository root with the sibling dataset installed, reconstruct first errors and verify all three sets of published measurements.

~~~bash
source experiments/earned_operations/env.sh
python "$R/barrier.py"
python "$R/assess.py" --verify
python "$R/equal.py" --verify
python "$R/transfer_volume.py" --verify
~~~

For a full rebuild use the cached [catalog points](../first_operation/README.md#reproduction), [observed training histories](../observed_history/README.md#reproduction), original service archive and [shared readings](../shared_names/README.md#reproduction). Only fitting needs CUDA. The scripts store compressed model weights and predictions under the external working directory. No new model was selected for release.

~~~bash
source experiments/earned_operations/env.sh
python "$R/menus.py"
env -u CUDA_VISIBLE_DEVICES python "$R/fit.py"
python "$R/freeze_actions.py"
python "$R/assess.py"
python "$R/replay.py"
python "$R/equal.py"
env -u CUDA_VISIBLE_DEVICES python "$R/calibrate.py"
python "$R/transfer_volume.py"
python "$R/replay_transfer.py"
~~~

The independent first-seed replay checked 175,786 decisions across the three variants and two policies, including repeated visits to the same message, and 28,943 with the transferred cutoff. The checks compare action identity and arguments or silence at every reached step. The evaluator also reproduces previous combined and priced totals. Unit tests check that changing the present or future cannot affect the preceding prediction and that incremental evaluation matches batch evaluation.
