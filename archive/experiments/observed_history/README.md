# Can the selector learn from the information it will have at run time?

We retrained the selector on all 16,142 demonstrations after suppressing the system's speech, keeping the same observed operations and results.<br>
Without system speech, test completions rose from 160 to 191 of 4,201. First wrong proposals rose from 839 to 966, including 63 incorrect transactional proposals.<br>
Keep the earlier policy. The comparison supports an effect of training history, with a substantial cost in errors and weaker performance when speech is visible.

[Protocol](protocol.md) · [Targets](targets.json) · [Training](fit.json) · [Sealed decisions](frozen.json) · [Results](results.json) · [Published records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/2aa3eaa7a929c59a1650e71595f569101cc2ba2b/dataset/toolVSS/DISCOURSE.md#training-and-evaluating-with-system-speech-hidden)

## What changed before learning

Of 50,623 required operations, the training menus supplied 35,981 exact calls with system speech. Hiding it removed 14,832 exact alternatives and added 402, leaving 21,551. The count of training dialogues with every required call available fell from [5,999](../joint_transition/fit_ceiling.json) to [1,415](targets.json). These are counts of attainable reference paths. The remaining 114,359 decision points still have a wait target. All positions and the total number of proposals stayed fixed. Hiding speech changed the evidence available for their arguments.

## What changed after learning

The two test selectors received the same menus within each condition. Counts of complete paths include the timing of every operation. The development panel contains 2,482 dialogues and test contains 4,201, of which 3,577 have several calls. We counted the first mismatch on a path even if another reply might have been reasonable.

| Measure | Dev retained | Dev matched training | Test retained | Test matched training |
|---|---:|---:|---:|---:|
| Complete without system speech | 77 | 82 | 160 | 191 |
| Of these, multiple calls | 19 | 24 | 20 | 32 |
| Of these, opening on unseen service | 13 | 13 | 77 | 96 |
| Matched first operation without an earlier error | 1,009 | 1,084 | 1,435 | 1,555 |
| Total matching operations before divergence | 1,254 | 1,391 | 1,736 | 1,919 |
| Wrong operation at first divergence | 716 | 758 | 839 | 966 |
| Of these, transactional | 0 | 28 | 0 | 63 |
| Complete with system speech | 326 | 208 | 545 | 396 |
| First divergence is wrong proposal with speech | 865 | 831 | 1,177 | 1,147 |
| Local exact calls on recorded prefixes | 1,751 | 1,288 | 2,176 | 1,335 |
| Local wrong proposals on recorded prefixes | 397 | 650 | 720 | 1,352 |
| Exact sequences of local decisions | 773 | 433 | 899 | 399 |
| Wrong proposals on all recorded prefixes | 1,363 | 1,468 | 2,523 | 2,759 |
| Of these, transactional | 198 | 392 | 801 | 1,136 |

| Paired change | New occurrences | Removed occurrences | Change in percentage points | 95% interval |
|---|---:|---:|---:|---:|
| Development, hidden paths | 11 | 6 | +0.20 | [-0.12, +0.52] |
| Development, hidden paths with several calls | 10 | 5 | +0.22 | [-0.09, +0.58] |
| Development, hidden wrong first divergences | 132 | 90 | +1.69 | [+0.48, +2.86] |
| Development, visible paths | 14 | 132 | -4.75 | [-5.68, -3.87] |
| Test, hidden paths | 37 | 6 | +0.74 | [+0.43, +1.05] |
| Test, hidden paths with several calls | 13 | 1 | +0.34 | [+0.14, +0.56] |
| Test, hidden wrong first divergences | 255 | 128 | +3.02 | [+2.12, +3.93] |
| Test, visible paths | 22 | 171 | -3.55 | [-4.17, -2.93] |

The intervals use 10,000 paired bootstrap samples of entire dialogues. On the isolated panel the earlier selector proposed operations on 199 of 5,000 SODA messages and the newly trained selector on 176, with no transactional proposals in either case.

The test difference in hidden completions meets the declared statistical condition. The change on development is positive but its interval includes zero. The policy reaches the first correct operation 120 more times on test. Completion improves by 31 dialogues, including 12 with several calls. With the system speech available at evaluation, the same model loses 149 completions. These results are conditional on the two previously inspected panels, the fixed parent models and a single training seed.

## Where the cost comes from

On the hidden test, the first mismatch becomes an incorrect proposal in 255 dialogues and ceases to be one in 128. Of the 63 wrong transactional proposals, **39 occur when no call is due and 24 when the required operation is missing from the available choices**. On development the corresponding counts are 19 and 9. None of these errors was a choice between an offered correct transaction and a competing proposal. An absent reference does not prove that the speaker refused an action. No actual service was contacted.

The comparison leaves the training of the parent models unchanged. It also recomputes the availability targets when observations change. We cannot attribute the difference to a single learned feature. Improving the selector alone would still leave a ceiling of 285 complete hidden test paths. We finish this comparison here. For a future action model, record what the agent actually presented, what observation it requested and which action the speaker authorized. An action with an unknown consequence should retain that uncertainty. Any evaluation of a new intervention must separate observed outcomes from missing continuations.

## Training and replay

A fixed menu contains fully specified operations with arguments. The selector can also wait or signal that the reference operation is unavailable. Both of these last decisions produce silence in the operation log. [The audit](../result_focus/availability.json) exposed two different reasons to investigate silence. First, the correct action was missing in 2,125 of 2,660 initial failures at the required turn. Second, the selector sometimes withheld an operation even when the right result and the correct binding were available.

The retained selector learned from both speakers. Removing system speech changes its inputs and can change whether the exact action is available during training. The [protocol](protocol.md) tests this mismatch once, without changing the parent models, adding another interpretation or reordering result rows. It compares two 29,507-parameter policies using the first 25 features of the same scorer, with the same initialization, training order and optimizer. Each sees 164,982 decisions from 16,142 training dialogues for 12 passes, on CPU. Training uses spaCy-direct. Both evaluation policies use the same rVSS readings. The first proposal matrices and first targets are checked for exact equality across training histories.

The hidden replay admits a service result only after an exact operation from the policy itself. Each branch stops at its first mismatch to the archive. The next user utterance is still from the original conversation, even if the original system question was suppressed. The experiment cannot reveal what a user would have said after a different question. Recorded-prefix scores include positions after an earlier mistake and use the original system language. The two conditions answer different questions. Only the hidden condition is the primary endpoint.

## Earlier interpretation with observed history

The [integration protocol](integration.md) crosses two selectors with two ways of binding values. Early interpretation uses a [fixed table learned from the training archive](../shared_names/README.md) and fresh rVSS readings of alternative expressions. Retraining used blank system utterances. Both together use the same retrained weights and the early readings during binding. All variants nominate operations from the original user input. Neither of the earlier vetoes is enabled.

[Sealed proposals](integration-frozen.json) · [Results and overlap by dialogue](integration-results.json) · [Published records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/3cdbf30d/dataset/toolVSS/DISCOURSE.md#early-interpretation-with-observed-history)

| Measure | Dev retained | Dev early | Dev retrained | Dev both | Test retained | Test early | Test retrained | Test both |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Complete without system speech | 77 | 108 | 82 | 112 | 160 | 189 | 191 | 225 |
| Of these, with multiple calls | 19 | 26 | 24 | 31 | 20 | 23 | 32 | 33 |
| Wrong proposal at first divergence | 716 | 734 | 758 | 789 | 839 | 880 | 966 | 1,052 |
| Of these, transactional | 0 | 0 | 28 | 37 | 0 | 0 | 63 | 69 |
| Local exact calls on recorded prefixes | 1,751 | 1,782 | 1,288 | 1,305 | 2,176 | 2,213 | 1,335 | 1,349 |
| Local wrong proposals on recorded prefixes | 397 | 365 | 650 | 634 | 720 | 686 | 1,352 | 1,345 |
| Exact sequences on recorded prefixes | 773 | 782 | 433 | 432 | 899 | 916 | 399 | 402 |
| Complete with system speech | 326 | 410 | 208 | 260 | 545 | 605 | 396 | 436 |
| Wrong proposal at first divergence with speech | 865 | 874 | 831 | 865 | 1,177 | 1,258 | 1,147 | 1,266 |
| Proposals per 5,000 isolated SODA messages | 199 | 200 | 176 | 176 | 199 | 200 | 176 | 176 |

On the 4,201 test dialogues with the system text suppressed, the combination gains 71 and loses six relative to the retained selector, +1.55 percentage points [1.17, 1.95]. On 2,482 development dialogues it gains 41 and loses six, +1.41 [0.89, 1.93]. Of the net gain of 65 on test, 13 are dialogues with several operations. Only 33 of 3,577 such dialogues complete.

On test the combination preserves all 191 successes of retraining alone and adds 34, +0.81 points [0.55, 1.10]. Of these, 27 also succeed with early interpretation alone. Seven are unique to the combination, all on dialogues requiring a single operation. Eight successes of early interpretation disappear. On development, five successes are unique to the combination, while twelve successes of early interpretation disappear. Relative to early interpretation alone, the development change is +0.16 [−0.24, 0.56].

The cost rises on both panels. Relative to the retained model, 361 test paths acquire a wrong first proposal and 148 lose one, +5.07 points [4.05, 6.14]. On development the increase is +2.94 [1.57, 4.31]. The combination reaches 69 wrong transactional proposals on test, six more than retraining alone. In 43 of those 69 cases no proposal was due at that turn. In 26 a proposal was due but the selected operation or its arguments differed. The split on development was 26 and 11. Relative to retraining alone it gains just one net test completion with multiple operations. Keep the original policy. The two changes complement each other on many single-operation dialogues. The results provide little evidence for improved navigation through a longer conversation.

The paired intervals use 10,000 dialogue resamples. The four digits in each overlap pattern follow the table order within a split. A one denotes a success for the completion table and a wrong proposal for the error table. This replay still supplies the next recorded user message after a silent step. The [separate intervention check](../matched_interventions/README.md) asks whether an agent can elicit each reply. No transactions are executed.

## Reproduction

Use the [result focus environment](../result_focus/README.md#reproduction) with the sibling dataset. Verification uses the published numerical records. Regeneration additionally needs the local parent weights, syntax caches and the original joint transition input archives. All model and feature artifacts for this comparison stay under the external data directory.

```bash
source experiments/observed_history/env.sh
python "$OBS/targets_observed.py" --verify
python "$OBS/score_observed.py" --verify
python "$OBS/score_combination.py" --verify
```

```bash
source experiments/observed_history/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$OBS/train_observed.py"
python "$OBS/targets_observed.py"
python "$OBS/replay_observed.py"
python "$OBS/score_observed.py"
# With the alternate readings from shared_names
python "$OBS/combine_observed.py"
python "$OBS/score_combination.py"
```
