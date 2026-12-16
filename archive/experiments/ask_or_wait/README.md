# Can toolVSS learn when to interrupt?

We compared asking and waiting at the first menu with one missing argument, then trained on their observed consequences.<br>
The history model gained 117 strict development paths and six test paths. First wrong proposals increased by 24 and 19 respectively.<br>
Keep the existing research policy. Ranking improved within contracts, but estimated success transferred poorly and this intervention has little room to improve whole paths.

[Protocol](protocol.md) · [Paired training](train.json) · [Fit](fit.json) · [Frozen decisions](frozen.json) · [Scores](results.json) · [Online replay](replay.json) · [Transfer](transfer.json) · [Path differences](distance.json) · [Data and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/50dc202f/dataset/toolVSS/DISCOURSE.md#learning-whether-to-ask)

## Which part of a path could one question change?

The [previous experiment](../one_clarification/README.md) supplies the same two alternatives on every reached first menu. Continue without an interruption, or let a cooperative simulated user choose one acceptable option. The response can unlock an operation, including a premature or incorrect one. The first wrong, missing or extra call ends the path. Strict success requires exact timing, methods and argument dictionaries throughout, plus an exact operation immediately after any interruption. A refusal costs strict success even if all calls match. Actual system utterances and user messages are recorded. No external service runs. These are structured choices, with no generated dialogue.

With perfect foresight, asking only on the 47 winning menus could raise strict test paths from 498 to **545 of 4,201**. This bound applies to this particular first menu and two continuations. Permitting a canonical answer outside the offered options is a different intervention. The [previous audit](../one_clarification/opportunity.json) found 189 dialogues with just one missing mandatory argument standing between the policy and a complete path.

After scoring, we counted the minimum number of recorded decisions that would have to be substituted to follow the demonstrated path exactly. Every hypothetical substitution repairs that turn completely, including the method and all arguments, and restores the recorded prefix. This is a diagnostic with the answers supplied. A different valid solution or a user who responds differently could change the path.

| Test paths by disagreements on the recorded prefixes | Count |
|---|---:|
| Already correct | 498 |
| Only argument differences at correctly nominated methods | 845 |
| Operation or timing differences only, with other matched methods exact | 1,200 |
| Both kinds of differences at separate steps | 1,658 |

Of the 3,703 failing paths, 1,141 differ at exactly one turn and 2,562 differ at two or more. Even perfect arguments everywhere a correct method was nominated would leave 2,858 paths with a timing or method problem. A missing nomination hides the argument quality at that step. The first divergence occurred before or at the first operation in 2,530 paths, including 67 early proposals, 800 missing nominations, 354 wrong methods and 1,309 correct nominations with different arguments. This is why entry has to be evaluated jointly. The [conditional scorecard](../contract_grounding/README.md) gives 2,191 exact local calls of 3,678, 1,033 wrong local proposals over 33,219 decisions and 857 exact post-entry sequences of 2,594. It assumes a service is already active.

## What was learned

On **16,142** existing Schema-Guided Dialogue training dialogues we reached **3,574** first menus before divergence. Three upstream models for movement, binding and destination were each trained on the opposite half of these dialogues. We checked all six hashes. Addressing, revision and evidence tables were shared across training. This is partial cross-fitting. Training uses the existing spaCy-direct cache, evaluation the fixed rVSS readings. Both held panels have been inspected in prior experiments. No new human labels, language model or example-specific rules were used.

We simulated both actions from the same observed prefix. An answer immediately restored the demonstrated action in 698 cases, gained 513 strict paths and sacrificed 287 others. There were 238 additional first wrong proposals. Four regularized logistic estimates predict these four binary outcomes separately. They share a decision rule fixed before fitting. Immediate success must exceed one half. The probability of a strict gain must exceed both that of a strict loss and that of a new wrong proposal.

* Schedule uses 13 features of the contract, option source, step, previous call count and operation structure.
* History adds evidence from the prefix, menu, candidate assignments and existing model scores for a total of 54 features. No service, role or dialogue ID enters either fit. Public structure can still identify recurring contracts.
* Public asks whenever the first menu is a schema enumeration. This comparison was motivated by the prior measurements.

The models occupy 1,241 and 3,206 bytes respectively in compressed NumPy archives, excluding the shared policy. Rejected weights remain in external storage. Both alternatives' decisions were frozen before joining them to the [published outcomes](../one_clarification/results.json). A fresh sequential run matched every reached decision, probability, reply indicator, immediate result, matched-call count, first error type and completion status. That run supplies only the agent's own matching calls with their recorded results. It never consults future turns to choose whether to interrupt. Only the simulated respondent can use its next demonstrated goal to answer.

## Matched outcomes

| Test outcome | Silence | Always | Public | Schedule | History |
|---|---:|---:|---:|---:|---:|
| Questions | 0 | 889 | 127 | 52 | 45 |
| Refusals | 0 | 642 | 22 | 19 | 9 |
| Immediate correct operations after answer | 0 | 106 | 62 | 14 | 21 |
| Immediate wrong operations after answer | 0 | 141 | 43 | 19 | 15 |
| Strict gains / losses | 0 / 0 | 47 / 20 | 24 / 2 | 4 / 1 | 6 / 0 |
| Strict paths / 4,201 | 498 | 525 | 520 | 501 | 504 |
| With multiple calls / 3,577 | 244 | 265 | 259 | 245 | 249 |
| Opening on unseen service / 3,027 | 277 | 295 | 295 | 280 | 281 |
| First wrong proposals | 1,049 | 1,197 | 1,094 | 1,062 | 1,068 |
| Of which transactional | 210 | 299 | 240 | 217 | 222 |
| Questions on isolated SODA turns / 5,000 | 0 | 17 | 0 | 0 | 0 |
| Wrong proposals on those turns | 50 | 50 | 50 | 50 | 50 |

| Development outcome | Silence | Always | Public | Schedule | History |
|---|---:|---:|---:|---:|---:|
| Questions | 0 | 692 | 280 | 156 | 169 |
| Strict paths / 2,482 | 275 | 409 | 416 | 387 | 392 |
| First wrong proposals | 813 | 892 | 873 | 839 | 837 |
| Of which transactional | 93 | 113 | 108 | 107 | 104 |

History versus silence improves strict completion on test by 0.14 percentage points [0.05, 0.26] and raises wrong proposals by 0.45 points [0.26, 0.67]. Against schedule, the strict difference is +0.07 [−0.05, 0.19]. On development the strict differences are +4.71 [3.87, 5.56] and +0.20 [−0.28, 0.68]. Intervals use 10,000 paired resamples by dialogue conditional on the fitted models. They do not account for reuse of the panels.

**Decision.** All four alternatives fail the predeclared constraint on errors. At an incomplete action, silence emits no proposal. A refusal leaves its subsequent calls unchanged. If a call is due now, silence ends with an omission. An answered question can add a wrong proposal immediately or at a later reached turn. If no call is due, an answer produces a wrong proposal immediately. Thus the count of paths ending in a wrong proposal cannot fall with this intervention. The rule requires zero additional such paths. Keep that requirement for this experiment and report omissions and incorrect proposals separately.

## Is there evidence of sensitivity to the conversation?

For each method, missing role and source of options, keep the exact count selected and place those decisions uniformly at random in that group. The expectation is analytic. For each dialogue, weight the difference between asking and silence by the group's selection fraction. On test 39 of the history model's 45 questions could move within their group. Random placement yields 14.03 immediate successes, 502.10 strict paths and 1,064.69 first wrong proposals in expectation. History obtains 21, 504 and 1,068. On development 168 of 169 could move. The corresponding expectations are 137.45, 380.34 and 845.13, compared with 154, 392 and 837.

Within identical groups, the history model ranks a productive question above an unproductive one in 77.69% of 1,793 test pairs. Schedule achieves 62.19%, counting ties as half. On development the proportions are 79.03% and 55.87% across 4,292 pairs. Pairs share dialogues. The history features include menu contents and confidence from other models. The comparison isolates neither long-term recall nor language understanding.

**Where transfer fails.** On development 168 of 169 selected questions target a service seen during training. RideSharing alone contributes 85 of 117 additional paths. On test **44 of 45** target an unseen service. RentalCars contributes two of six gains. The service at the question may differ from the opening service. Summing immediate success probabilities predicts 155.81 correct calls on development and 39.70 on test. Observed counts are 154 and 21. The shift involves several factors including more non-enumerated alternatives. These measurements cannot establish a unique cause.

The 45 test questions include nine refusals and 15 immediate mistakes. Two are premature, six differ only by a declared default and seven have other argument differences. Thirteen of those mistakes increase the first-error count. Six additional wrong proposals occur later on newly reached steps. Even a useful clarification can leave another part of the trajectory unresolved.

## Reproduction

Use the [previous setup](../one_clarification/README.md#reproduction). The first two Python commands verify the published ledgers and scores with the sibling dataset. Regeneration uses the saved opposite-half [movement and binding weights](../obligations/README.md#reproduction) and [destination weights](../question_value/README.md#reproduction), reader caches and previous frozen proposals. No new upstream training is required when those files are present.

```bash
source experiments/ask_or_wait/env.sh
python "$UTIL/training_ledger.py"
python "$UTIL/effect_score.py" --verify
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$UTIL/training_paths.py"
python "$UTIL/training_ledger.py" --publish
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$UTIL/fit_effects.py"
python "$UTIL/freeze_decisions.py"
python "$UTIL/effect_score.py" --publish
python "$UTIL/check_policy.py"
python "$UTIL/transfer.py"
python "$UTIL/path_distance.py"
python -m unittest discover -s tests -p 'test_*.py'
```
