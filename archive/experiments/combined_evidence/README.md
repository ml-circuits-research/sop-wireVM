# Testing the combined toolVSS checks

We combined early interpretation with the evidence selector and the active-goal check, then ran the complete dialogues with and without recorded system speech.<br>
With system language hidden, early interpretation raised test completion from 160 to 189. Both checks combined reduced wrong proposals from 839 to 289 but completed only 100.<br>
Keep the previous policy as the offline reference. The two checks discard necessary operations. No release.

[Protocol](protocol.md) · [Replay](run.py) · [Sealed outputs](frozen.json) · [Scoring](evaluate.py) · [Paired comparisons](results.json) · [Ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/c278a656/dataset/toolVSS/DISCOURSE.md#testing-combined-evidence)

## What changes

The [retained selector](../joint_transition/README.md) uses scores and structure to choose among complete operations. [Early interpretation](../shared_names/README.md) adds another reading before binding. The evidence check lets this choice pass if the alternative selector with role evidence also wants to propose an operation. It need not pick the same method. The context check uses the [history membership estimator](../active_goal/README.md) at its original cutoff, only before the first accepted operation. Both checks can suppress a proposal. Neither can supply a missing one. The combined arm applies both to the early choice. Only the combined arm is compared for retention. The other arms show the cost and benefit of each check.

There are two environments. On the conventional scorecard all activity uses recorded prefixes. Exact local operations match the method and entire argument dictionary. Local errors count wrong local proposals including extra ones. Conditional sequences also require correct movement on nonlocal turns. A veto is a stay after entry. The whole path requires exact operations and timing from the opening. In the primary environment all system words and their syntax are suppressed. Each policy receives recorded service rows only after making a matching proposal itself. The first discrepancy stops that policy. Recorded user speech still responds to the original system and can depend on unseen questions. Neither test includes autonomous user responses, actual service execution or free-form language generation.

At each protected step an independent bound may suppress an extra operation when the record requires none. It cannot substitute a different operation. All branches still alive after a given step must have proposed identical operations through that step. This allows sharing observations without giving any policy information from an already stopped branch. The upper bound also shows how many original successes can still be reached with perfect vetoes applied to early interpretation.

## Test

| Outcome | Retained | Early | Early + evidence | Early + membership | Early + both |
|---|---:|---:|---:|---:|---:|
| Complete without system text / 4,201 | 160 | 189 | 161 | 115 | 100 |
| Of which several calls / 3,577 | 20 | 23 | 9 | 11 | 3 |
| Wrong proposals reached without system text / 4,201 | 839 | 880 | 455 | 592 | 289 |
| Exact local operations / 3,678 | 2,176 | 2,213 | 1,982 | 2,213 | 1,982 |
| Wrong local proposals / 33,219 | 720 | 686 | 297 | 686 | 297 |
| Exact local sequences / 2,594 | 899 | 916 | 681 | 916 | 681 |
| Complete with system text / 4,201 | 545 | 605 | 481 | 550 | 430 |
| First wrong proposals with system text / 4,201 | 1,177 | 1,258 | 615 | 1,155 | 545 |
| Wrong on all recorded prefixes / 42,297 | 2,523 | 2,540 | 1,218 | 2,458 | 1,161 |
| Wrong transactional on recorded prefixes / 42,297 | 801 | 802 | 404 | 796 | 404 |

## Development

| Outcome | Retained | Early | Early + evidence | Early + membership | Early + both |
|---|---:|---:|---:|---:|---:|
| Complete without system text / 2,482 | 77 | 108 | 106 | 70 | 68 |
| Of which several calls / 2,247 | 19 | 26 | 25 | 12 | 12 |
| Wrong proposals reached without system text / 2,482 | 716 | 734 | 358 | 541 | 261 |
| Exact local operations / 2,770 | 1,751 | 1,782 | 1,686 | 1,782 | 1,686 |
| Wrong local proposals / 18,837 | 397 | 365 | 152 | 365 | 152 |
| Exact local sequences / 1,883 | 773 | 782 | 655 | 782 | 655 |
| Complete with system text / 2,482 | 326 | 410 | 339 | 388 | 324 |
| First wrong proposals with system text / 2,482 | 865 | 874 | 431 | 833 | 413 |
| Wrong on all recorded prefixes / 24,363 | 1,363 | 1,328 | 652 | 1,300 | 639 |
| Wrong transactional on recorded prefixes / 24,363 | 198 | 205 | 109 | 201 | 108 |

On 5,000 isolated SODA messages there were 199, 200, 11, 4 and 1 proposals respectively. All were nontransactional. These messages have no service-intent annotations. Both combined checks reduce activation almost completely on this control. The membership model was trained on recorded contexts before a first operation. Hiding system speech removes part of its input. A flag for being outside a task can also reflect a different distribution of observations.

On test the combined policy with system speech hidden retained 87 of 160 successes, gained 13 and lost 73. Its paired difference was −1.43 percentage points with a 95% interval of [−1.86, −1.02]. Development gained 21 and lost 30. Early interpretation alone retained 160 and gained 29 on test, +0.69 points [0.45, 0.95]. It reached 41 additional incorrect proposals on test and 18 on development. Just three of the 29 net additional completions had multiple operations. Only the predeclared combined policy was eligible for retention. Both panels were previously inspected.

## What a perfect choice could change

| Ceiling with system speech suppressed | Development / 2,482 | Test / 4,201 |
|---|---:|---:|
| Perfect veto on early proposals | 119 | 191 |
| Pick any complete original option or wait | 175 | 285 |
| Pick any complete early option or wait | 224 | 335 |
| Choose from the union or wait | 230 | 335 |
| Of these, paths with multiple calls | 118 | 74 |

The perfect veto retains 76 and 160 original successes. Relative to early interpretation alone even perfect suppression can buy just two more test completions. In the union of the two menus, 710 test dialogues first become unreachable because the required method is missing. Another 3,156 first become unreachable when the method exists but the required dictionary is absent. Only 335 have a valid option at every call. An incorrect assignment can mean an omitted, wrong or extra argument. The data do not imply that every such value was recoverable from speech. A missing question, a reference to an unseen selection or an arbitrary equivalent choice may make the historical dictionary unidentifiable.

[Bound definition](reach.md) · [Numerical result](reach.json). The diagnostic reads only user speech on the agent side. The evaluator can wait until each recorded operation, selects an exact proposal when one exists and then supplies its recorded result. It stops when neither menu has an exact proposal. Original and early reachability are tracked separately until then. Intervals use 10,000 paired resamples of complete dialogues, conditional on the inspected panels.

## Reproduction

From the repository root, the verification command reads the published ledgers with the sibling dataset. Rebuilding also requires the [earlier setup](../shared_names/README.md#reproduction), including the alternate readings and the original research-only joint selector. Weight digests are checked. The hidden control is checked per dialogue against [the masking study](../language_core/hidden.json). The visible totals are checked against both earlier policies.

```bash
source experiments/combined_evidence/env.sh
python "$CO/evaluate.py" --verify
python "$CO/reach.py" --verify
# To rebuild
python "$CO/reach.py"
python "$CO/run.py"
python "$CO/evaluate.py"
```

## How far could better evidence move the ceiling?

This [additional diagnostic](visibility.md) follows every required operation on a reference-restored prefix. It gives the evaluator ideal timing and the correct method if available. It lets the evaluator remove optional extras and recombine values. The entries are cumulative ceilings, including every earlier source. Presence in a public list or in a returned row does not establish the intended value.

| Allowed sources | Development | Test | Multiple calls on test |
|---|---:|---:|---:|
| One exact operation in either menu | 230 | 335 | 74 |
| Recombine values already offered in each required role and any supplied optional role | 461 | 543 | 176 |
| Also allow observed user literals, conversions, previous calls and stable result values | 571 | 763 | 353 |
| Also use projected values across roles | 572 | 766 | 356 |
| Also use any unfiltered result row | 1,136 | 1,235 | 825 |
| Also supply public options and defaults | 1,419 | 1,797 | 1,330 |
| Also use literal or converted values in previous system utterances | 1,636 | 2,149 | 1,654 |
| Supply every value when the method is present | 2,041 | 2,725 | 2,194 |

If public options are admitted before arbitrary result rows the test ceiling is 971. Giving access to all unfiltered rows first adds 469 whole test paths, all with several calls. Those rows can be mutually incompatible. The gain is a reason to study which row is in focus. It cannot be used as an estimate of achievable performance.

At the first unavailable operation in each of the 3,156 test dialogues with an available method, 728 could be repaired by recombining role candidates, 447 more by direct observations, 5 more by transfers across the rest of the projected state, 440 more from any result row, 681 more from public options, 322 more from prior system speech and 533 still had a gap. Later failures are why the full-path comparison differs. [Counts](visibility.json) · [Per-call data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/149710b0/dataset/toolVSS/DISCOURSE.md#observable-argument-bounds)

```bash
source experiments/combined_evidence/env.sh
python "$CO/visibility.py" --verify
# To rebuild
python "$CO/visibility.py"
```
