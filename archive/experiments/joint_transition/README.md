# Choosing between complete transitions

We built competing operations before choosing what to do and tested whether showing the evidence behind the arguments improves that choice.<br>
The scores-only model completed 545 test paths, the original policy 498 and the model with additional evidence 495. The latter made far fewer incorrect proposals.<br>
Keep scores-only offline for research. It proposes too many operations on isolated social messages. The largest limitation is the absence of a correct assignment for the proposed method.

[Protocol](protocol.md) · [Method and definitions](method.md) · [Training](fit.json) · [Frozen choices](frozen.json) · [Scores and intervals](results.json) · [Sequential replay](replay.json) · [First differences](breakdown.json) · [Post-score coverage design](coverage.md) · [Coverage](coverage.json) · [Numerical ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/585e7987/dataset/toolVSS/DISCOURSE.md#joint-choice-of-the-next-transition)

## Does the correct operation exist in the search space?

At each of 42,297 test decisions the agent can wait or propose a complete operation. In addition to every local method it considers the three leading external methods. Each has one assignment from the existing interpreter. A learned selector can also indicate that the needed action is unavailable, which emits no proposal. The **serial** baseline fixes the movement and the timing before binding. The **scores** model compares candidate methods, their timing, structure and whether all required arguments are assigned. The **joint** model also sees the evidence behind those assignments. All use the same sources. Only the learned decision heads are new.

| Test calls | Required | Method present | Exact assignment offered | Exact with serial policy |
|---|---:|---:|---:|---:|
| Entry | 4,201 | 4,060 | 2,219 | 1,690 |
| Local | 3,678 | 3,678 | 2,484 | 2,191 |
| Change of service | 5,360 | 4,887 | 2,138 | 1,302 |
| Total | 13,239 | 12,625 | 6,841 | 5,183 |

Supply the correct choice offline at each turn, including the ability to suppress premature calls. With just the original timed proposal this yields **506** complete test paths. With all offered methods it yields **797**. These bounds agree with the frozen proposals. They assume that speech stays fixed.

After scoring, we reconstructed the earlier role alternatives for all 5,784 calls where the correct method was offered with the wrong arguments. In 1,732 cases the needed values were available under their own roles. These errors involve only omitted arguments in 829, only wrong values in 520, only unwanted arguments in 197, and a mixture in 186. In **4,052** cases at least one value was absent under its role. Of the original policy's 3,703 first failures, 1,996 are in the latter category, 628 could use a different combination, 791 had the exact action available, 198 lacked the correct method and 90 emitted an extra call.

| Reference-assisted ceiling, perfect timing | Development / 2,482 | Test / 4,201 |
|---|---:|---:|
| Exact choices in the frozen set | 547 | 797 |
| Also allow arbitrary combinations of existing role alternatives | 956 | 1,326 |
| Also supply all missing values if the method occurs | 2,327 | 3,628 |

The difference between 797 and 1,326 is an upper bound of **529 additional paths** from revisiting assignments with current witnesses. Another 2,302 test paths have every required method in the shortlist but lack some necessary value under its role. The other 573 lack at least one method. Values individually available may have incompatible sources. A reference value absent from the grid could be present in the dialogue or implied by the contract.

## What transfers

| Measure | Serial | Scores | Joint |
|---|---:|---:|---:|
| Strict test paths / 4,201 | 498 | **545** | 495 |
| With several operations / 3,577 | 244 | 281 | 234 |
| Opening on an unseen service / 3,027 | 277 | 304 | 283 |
| Through first operation with no earlier error | 1,671 | 1,764 | 1,589 |
| Correct calls reached before first error | 2,526 | 2,772 | 2,492 |
| Paths ending in an incorrect proposal | 1,049 | 1,177 | 642 |
| Of which transactional | 210 | 201 | 79 |
| Strict development paths / 2,482 | 275 | 326 | 297 |
| Development paths ending in an incorrect proposal | 813 | 865 | 470 |
| Proposals on isolated SODA messages / 5,000 | 50 | 199 | 12 |

On test, scores versus serial improves strict completion by 1.12 percentage points, paired 95% interval [0.64, 1.62]. The improvement on development is 2.05 [1.21, 2.94]. Of the 47 net test gains, 31 come from dialogues opening in Services. Excluding this domain leaves 16 net gains. In the unseen opening subset, the improvement is 0.89 [0.33, 1.48]. These panels were previously inspected. With the joint model, test completion relative to serial changes by −0.07 [−0.69, 0.55]. Relative to scores alone the change is −1.19 [−1.76, −0.62] on test and −1.17 [−2.05, −0.28] on development.

**Where the difference comes from.** Scores recovers 77 test paths and loses 30. On 71 recovered paths the first useful change supplies an action where serial emitted nothing. Six suppress an extra call. None first improves by replacing one emitted method with another. A silent step can include an incomplete nomination. Compared with scores, joint gains 48 and loses 98. In **96 of those 98 losses** the first damaging change withholds a correct operation. Extra evidence helps detect uncertainty but the current decision rule has no way to resolve it.

| All recorded prefixes, including those after errors | Serial | Scores | Joint |
|---|---:|---:|---:|
| Exact test calls / 13,239 | 5,183 | 5,454 | 5,088 |
| Wrong proposals on 42,297 decisions | 2,581 | 2,523 | 1,372 |
| Of which transactional | 839 | 801 | 423 |
| Extra proposals on 29,058 turns expecting none | 220 | 309 | 190 |
| Local calls / 3,678 | 2,191 | 2,176 | 2,094 |
| Wrong local proposals on 33,219 decisions | 1,033 | 720 | 384 |
| Exact local sequences / 2,594 | 857 | 899 | 739 |
| Wrong development proposals | 1,502 | 1,363 | 793 |
| Of which transactional | 288 | 198 | 161 |

**Why the decision stays offline.** Scores qualifies under the declared all-prefix counts. On test the change in wrong proposals is −0.14 percentage points [−0.31, 0.04]. The direction is uncertain. In sequential replay, 271 additional paths end in an incorrect proposal and 143 cease doing so. In 159 of the 271 the new error replaces an omission at exactly the same step, 51 come earlier and 61 later. The net increase is 3.05 points [2.07, 4.00]. SODA exposure rises almost fourfold. There were no transactional proposals on those isolated messages. The joint model reduces first wrong proposals by 407 relative to serial, with more omissions. Neither approach establishes better autonomous chat. The extra argument evidence failed the specified completion comparison.

## Training and delivery

The [training archive](train.json) contains 779,969 candidate operations at 164,982 decisions across 16,142 dialogues. Of 50,623 demonstrated calls, 35,981 are reachable. Of the 14,642 missing calls, 12,939 have at least one complete competing proposal. The remaining 114,359 decisions are waits. We obtained [training targets](targets.json) directly from simulated operation logs. No human or language-model judgement was added.

On [the fitting set](fit_ceiling.json), scores and joint complete 4,320 and 4,506 paths respectively out of 5,999 reachable. They make 7,065 and 4,259 incorrect proposals. The improvement in completion reverses on both held panels. Candidate sets were partially cross-fitted for training. Parent model size, service mix and the reader differ between training and evaluation, so these results cannot isolate a single cause of transfer failure.

Each learned head has 29,507 parameters. The [retained scores-only head](../../models/toolVSS/transition-scores.npz) is 113,665 bytes compressed and requires the earlier catalog, interpreter and evidence models. Use TransitionScorer.load and JointPolicy with the [existing base policy](../one_clarification/freeze_questions.py). This add-on is derived from Schema-Guided Dialogue under CC BY-SA 4.0. The joint comparison head is 113,740 bytes and remains in external storage.

The sequential check reproduced all decisions at the 17,135 test prefixes reached by at least one policy. Median CPU time for the shared candidate set and both heads was 21.11 ms per test prefix, with the 95th percentile at 69.18 ms under 16 concurrent workers. This excludes syntax reading and service execution. The replay releases results only to an exactly matching operation. Both speakers' messages remain recorded. No browser model, real service or dialogue output changed.

## Reproduction

Start from the [paired clarification setup](../ask_or_wait/README.md#reproduction) and the sibling dataset. The verifier and breakdown commands use the numerical ledgers. Regeneration requires the saved earlier weights, reading caches, training archive and nomination snapshots. The two fitting runs share the same array of proposals. Dense caches stay in external storage.

```bash
source experiments/joint_transition/env.sh
python "$JOINT/targets.py"
python "$JOINT/transition_scores.py" --verify
python "$JOINT/coverage.py" --verify
python "$JOINT/breakdown.py"
```

Rebuild from the repository root using the training and evaluation readers separately.

```bash
source experiments/joint_transition/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$JOINT/pack_transitions.py" train
python "$JOINT/targets.py" --publish
python "$JOINT/learn_transition.py"
python "$JOINT/fit_ceiling.py"
python "$JOINT/pack_transitions.py" dev test soda
python "$JOINT/freeze_transitions.py"
python "$JOINT/transition_scores.py" --publish
python "$JOINT/breakdown.py"
python "$JOINT/replay_transitions.py"
python "$JOINT/coverage.py"
python -m unittest discover -s tests -p 'test_*.py'
```
