# Can a shared source keep the arguments of one operation together?

We held the operation and its timing fixed and tested whether selecting its arguments together preserves a consistent reading of the history.<br>
The two new decisions differed once in 7,977 proposals and both completed 524 test paths. The original completed 545.<br>
Keep the original selector offline. This representation gives the common source very little influence on the choice of several values together.

[Protocol](protocol.md) · [Reachability](headroom.json) · [Training examples](training.json) · [Targets](targets.json) · [Fit](fit.json) · [Input checks](check.json) · [Frozen predictions](frozen.json) · [Paired results](results.json) · [Sequential replay](replay.json) · [Dependence after scoring](variation.json) · [Ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/7150d56a/dataset/toolVSS/DISCOURSE.md#alternative-role-assignments-at-a-fixed-method)

## What could this decision change?

The [previous experiment](../joint_transition/README.md) allowed the timing, method and arguments to change. With perfect selection among the offered methods and combinations of values, at most 1,326 of 4,201 recorded paths could finish. Here we leave timing and method exactly as the retained scores-only policy chose them. This lowers the upper bound to **641**. Of the 96 potentially recoverable paths beyond the existing 545, 83 need one argument edit. We can never reach a missing method or invent an absent value by deciding between combinations.

## How we kept the comparison controlled

We used the existing 16,142 training dialogues. At each of 50,623 demonstrated operations the log supplies the method and time. The preceding history supplies the options, using the previous experiment's opposite-half models for binding, movement and destination and the shared training evidence. At evaluation only the parent's actual proposals get a new assignment. The reader is spaCy-direct on training and rVSS on both evaluation panels as before.

The [projection](../../wirevm/tools/assignment_space.py) retains supported values from each role's grid and any supplemental value already chosen by the interpreter. Its 80 features include contract evidence, source and recency. There are no learned IDs for methods, fields or values. A deliberate omission can be chosen for an optional field. A reference value missing from that field's options is unknown. We sum out these 11,443 roles and use the remaining 197,018 in training. The padding check reproduced all 7,466,913 membership bits between options and observation steps.

The [model](../../wirevm/tools/assignment_model.py) assigns weights to past steps cited as sources and to a background state. Given a source, the roles are conditionally independent. The score of each value can change when the source supports it. For an assignment v, the probability is

    P(v) = sum_s P(s) product_k P(v_k | s)

**Separate** chooses the most probable value of each role after summing over sources. **Together** chooses the most probable whole assignment. Both use exactly the same 30,723 parameters and options. In the joint search, allowing each source to maximize the remaining roles independently gives an upper bound on any common completion. Ties keep the parent's assignment. [Tests](../../tests/test_assignment_space.py) compare this search with exhaustive enumeration and include a case where the two decisions disagree.

One GPU run took 16.40 seconds over 12 passes, excluding data preparation. It produced a 117,303-byte compressed checkpoint retained externally. On the fitting examples, the marginal decision reproduced 37,815 of 40,686 fully supported calls. We used the last epoch as specified.

## Results

| Test measure | Original | Separate | Together |
|---|---:|---:|---:|
| Strict paths from opening / 4,201 | 545 | 524 | 524 |
| Paths with several operations / 3,577 | 281 | 269 | 269 |
| Paths opening on an unseen service / 3,027 | 304 | 287 | 287 |
| Paths stopped by a wrong proposal | 1,177 | 1,203 | 1,203 |
| Of those, transactional | 201 | 214 | 214 |
| Exact calls on recorded prefixes / 13,239 | 5,454 | 5,344 | 5,344 |
| Wrong proposals on 42,297 recorded prefixes | 2,523 | 2,633 | 2,633 |
| Of those, transactional | 801 | 905 | 905 |
| Exact local calls / 3,678 | 2,176 | 2,116 | 2,116 |
| Wrong local proposals on 33,219 decisions | 720 | 780 | 780 |
| Exact local sequences / 2,594 | 899 | 860 | 860 |
| Proposals on 5,000 isolated SODA messages | 199 | 199 | 199 |

Both alternatives gained 16 test paths and lost 37, a change of −0.50 percentage points with a paired 95% interval of [−0.86, −0.17]. On development both fell from 326 to 294 of 2,482. On a second parent, the serial selector, both fell from 498 to 475 on test and from 275 to 254 on development. Exposure to social messages is fixed by construction. The full report gives 10,000 paired resamples by dialogue for one seed. Both panels have been inspected repeatedly. The intervals cannot account for that reuse or for training variability.

Strict replay starts at the opening, recomputes choices from the observed prefix and only supplies a recorded result after an exact proposal. The first difference ends the path. Both voices remain recorded. This test cannot judge an alternative valid route or a recovery after divergence. The sequential run reproduced the counts across 16,902 test prefixes reached by at least one of the six combinations. No services were executed.

## Why was the difference so small?

The original selector emitted 7,977 proposals. In 6,022 the reference method and every needed role assignment were available. The two new decisions disagreed once and neither was correct there. On development the one disagreement among 5,289 proposals favored the separate decision without changing a completed path.

A [post-score diagnostic](variation.py) found 7,047 test proposals with alternatives on at least two roles. Varying the source changed the most likely value on two or more roles in just 37. For each proposal we also took the maximum total variation distance between a pair's joint distribution and the product of its marginals across role pairs. The median was 1.49e−9 and the 95th percentile was 0.000581. The trained source variable introduced little dependence in most decisions. Other representations could behave differently.

Relative to the original, choosing together gained 97 correct calls and lost 207 on recorded prefixes. Changing a single field accounted for 198 losses. Of all losses, 132 involved transactional methods. Both variants fail the retention rule. The result leaves open where the correct value disappears before an assignment can be scored. Missing from the right role, missing from every role and unsupported by the visible history are three different conditions.

## Reproduction

Run from the repository root with the sibling dataset. These commands check the published numerical ledgers and recompute the scores without the rejected checkpoint.

```bash
source experiments/assignment_space/env.sh
python "$COMBO/headroom.py"
python "$COMBO/targets_space.py"
python "$COMBO/measure_space.py" --verify
```

Rebuilding requires the [previous setup](../joint_transition/README.md#reproduction), including its external reader caches, training weights and frozen proposals. The publication commands regenerate the corresponding dataset files.

```bash
source experiments/assignment_space/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$COMBO/collect.py"
python "$COMBO/targets_space.py" --publish
CUDA_VISIBLE_DEVICES=0 python "$COMBO/fit_space.py"
CUDA_VISIBLE_DEVICES=0 python "$COMBO/check_fit.py"
python "$COMBO/freeze_space.py"
python "$COMBO/measure_space.py" --publish
python "$COMBO/replay_choices.py"
python "$COMBO/variation.py"
python -m unittest discover -s tests -p 'test_*.py'
```
