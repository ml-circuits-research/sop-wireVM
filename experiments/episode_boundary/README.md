# What should survive a change of service?

We independently shortened the history for choosing the next operation and finding its arguments, keeping the same user input, weights and local decisions.<br>
The previous candidate completed 492 of 4,201 test paths. Shortening only the destination history yielded 465 and raised wrong transactional proposals from 839 to 886.<br>
Keep full history. Investigate how to connect a new required role to earlier evidence and the public schema before increasing model size.

[Protocol fixed before prediction](protocol.md) · [Frozen predictions](frozen.json) · [Scores](results.json) · [Independent replay](replay.json) · [Diagnostic design](limits.md) · [Diagnostic results](limits.json) · [Numeric ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/ab378edf/dataset/toolVSS/DISCOURSE.md#history-at-a-change-of-service)

## What the reviewer’s figures measure

The [old audit and the top fifteen fields](../argument_sources/README.md#where-the-original-top-fifteen-missing-values-appear) counted 1,163 local operations with a value absent across all roles in the old representation. With the [current policy](../grounded_entry/README.md) and the recorded method supplied offline, 539 of 3,678 local operations lack at least one value under its required role. In 37 of those, every missing value exists under a different role. That leaves **502** missing at least one value across the current method's grid. The candidate pools cover different scopes. These counts describe availability under the reference method, including calls where the system would never select that method.

On the original conditional scorecard all four arms give **2,191/3,678 exact local calls**, **1,033 wrong local proposals in 33,219 decisions**, and **857/2,594 exact local sequences**. The 1,487 local errors divide into 602 movement or method errors, 399 correct nominations with unavailable arguments, and 486 correct nominations where the recorded combination is available. A local sequence only requires a departure signal at a change of service. This is why the entire scorecard can stay flat as the number of complete paths changes.

## Measured comparison

We intervene only when the local policy predicts a departure. A short history starts with the first user message after the previous call and leaves out the reply carrying its result. The previous service remains excluded in every case. The destination includes the decision to act now. Readings, the supplied clock and the filtered phrase table are unchanged. Shortening this view also removes the previous method feature and earlier word overlap from the catalog model. This is an intervention on the entire view, without isolating a specific mechanism.

| Outcome | Full history | Short for destination | Short for both | Short for arguments |
|---|---:|---:|---:|---:|
| Complete test paths / 4,201 | 492 | 465 | 426 | 417 |
| Complete paths involving service changes / 2,870 | 116 | 89 | 50 | 41 |
| Correct calls before first error / 13,239 | 2,496 | 2,444 | 2,300 | 2,248 |
| Correct service changes with recorded prefix / 5,360 | 1,291 | 1,159 | 861 | 746 |
| Correct destination at change, ignoring arguments / 5,360 | 2,668 | 2,539 | 2,539 | 2,668 |
| Wrong proposals / 42,297 test decisions | 2,617 | 2,484 | 2,322 | 2,273 |
| Of which transactional | 839 | 886 | 883 | 826 |
| Extra proposals / 29,058 turns with no operation | 220 | 207 | 199 | 200 |
| Complete development paths / 2,482 | 272 | 260 | 238 | 232 |
| Wrong proposals / 24,363 development decisions | 1,516 | 1,394 | 1,282 | 1,280 |
| Of which transactional | 288 | 295 | 294 | 289 |

The primary comparison gained 15 and lost 42 test paths, a difference of −0.64 percentage points [−1.00, −0.29]. On development it gained 17 and lost 29, −0.48 [−1.05, +0.04]. Even choosing among all four variants with knowledge of the answer at every turn would complete only 507 test paths. Estimates use 10,000 paired resamples by dialogue. Previous work has used both panels, so the intervals cannot correct for repeated inspection.

**Why some isolated checks are misleading.** On the 786 switches whose last user message occurs verbatim across dialogues with different destination methods, shortening destination history improves correct calls from 207 to 224. Across 3,078 switches with a reference value in an earlier call or result and no literal mention of that value in the short view, the same change hurts, from 862 to 654. Across the other 2,282 it helps, from 429 to 505. These groups use future labels for analysis. Overlap may reflect coincidences such as common numbers. It is unsuitable as a routing rule.

## Where the path breaks

Of 4,201 test dialogues, 2,555 diverge before or at the first operation. Of the 1,646 that pass entry, 854 first diverge at a service change, 277 at a local call and 23 with an extra call. The remaining 492 reproduce every call. At the 854 missed changes, 312 predict staying, 131 have no candidate after a departure, 139 nominate another method and 272 nominate the right method with different arguments.

The following analysis supplies the recorded method to the existing binder **after** scoring. The 854 missed changes separate into three groups. Correcting the method suffices in 227. In 145 the method's grid contains the required values but the binder does not select the exact dictionary. In 482 at least one value is missing under its role. Among those 482, 122 have all missing values in earlier calls or results, 87 in observed text, 30 in declared defaults, and 123 in public enumerations. The groups overlap. Allowing a mix of all four covers 253, leaving 229 unexplained by these probes. Availability alone cannot justify copying a value or silently filling a default.

### Diagnostic limits, with answers supplied

Each column below independently changes one part of the system at logged call times. Extra calls on turns expecting none still count as errors. The perfect selector may omit any extra fields and can use only the options actually offered under the recorded roles. Perfect arguments may use the answer even when absent from those options. Earlier observations are available only on a matched path. These are reference-assisted calculations, separate from the measured policies.

| Intervention on test | Current | Correct method, current binder | Perfect selector on nominated method | Perfect arguments on nominated method | Correct method and perfect selector |
|---|---:|---:|---:|---:|---:|
| All operations | 492 | 824 | 672 | 1,343 | 1,396 |
| First operation alone | 492 | 627 | 581 | 859 | 780 |
| Service changes alone | 492 | 606 | 520 | 630 | 714 |
| Local operations alone | 492 | 526 | 539 | 566 | 607 |

Fixing every argument of every correctly nominated local method can recover at most 74 complete test paths in this replay. The same ceiling at entry is 367 additional paths. The two effects cannot be added. Earlier mistakes prevent later improvements from being reached. The gap between 672 and 1,343 across all operations quantifies the extra room from making missing values available under the right roles, assuming perfect choice in both cases. It does not estimate an achievable gain.

The [sequential check](replay_boundary.py) recomputes every visited proposal from the first message. It appends only the agent's own matching proposal with the logged result, and stops before the next observation on disagreement. The archive provides both speakers' utterances, including confirmations. No service is invoked. Alternative valid plans receive no credit. This study cannot measure autonomous chat or the effect of generating a new clarification.

## Reproduction

Use the [previous preparation](../grounded_entry/README.md#reproduction) from the repository root. The verification commands need the sibling dataset checkout. Regenerating the projections also requires the earlier raw snapshots, readings and model bundles.

```bash
source experiments/episode_boundary/env.sh
python "$SHIFT/score_boundary.py" --verify
python "$SHIFT/inspect_limits.py" --verify
python "$SHIFT/freeze_boundary.py"
python "$SHIFT/score_boundary.py" --publish
python "$SHIFT/replay_boundary.py"
python "$SHIFT/inspect_limits.py"
python -m unittest discover -s tests -p 'test_*.py'
```
