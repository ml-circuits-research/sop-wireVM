# Can toolVSS help wireVSS when two choices have close scores?

This is an offline comparison using the released 66-operation models with type observations. No retraining or production changes.
Both models see the same committed world and the same current request. Each proposes a complete program. We compare the first operation or argument on which their choices differ, while the preceding calls are still identical.
Only the selected program advances the joint session. A separate session always follows wireVSS. The reference is executed independently and is used only for grading.

## Development and test

A margin is the score of the best legal choice minus that of the runner-up. For argument selection we divide by the square root of the query width. The margin is not a probability. For each decision type we fit one cutoff on either the wireVSS margin or its share of the sum of both margins. The tie rule for a zero sum keeps wireVSS. We maximize correct effects gained minus correct effects lost, breaking ties in favor of fewer substitutions. If there is no gain the rule never substitutes.

[The frozen rule](frozen.json) was selected on 20,604 development requests following wireVSS history. In that file the joint count is the control before fitting. The estimated 16 additional successes on operations and 173 on arguments assume unchanged history. These are selection statistics. Test sessions actually carry the consequences of each substitution. The test report counts wins and losses against independent wireVSS history. They include effects on later turns. The 95% interval resamples entire sessions in pairs 10,000 times with a fixed seed. Common requests and the additional identity and knowledge requests stay separate.

The run computes both full predictions even on agreements. It measures the decision rule. It does not measure latency for an optimized implementation that consults selectively.

## Run

Start with the [control comparison artifacts](../../README.md) and the same reader and dataset. The control preview must contain the original model ZIPs with the hashes in the frozen report. Separate the output directory from the control.

```sh
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/editor:$PYTHONPATH"
export CONTROL="$(realpath "$DR")/compare"
export DR="$CONTROL/continued/opinion"
mkdir -p "$DR/compare/typed"
ln -s "$CONTROL/typed/menu.json" "$DR/compare/typed/menu.json"
ln -s "$CONTROL/paired.jsonl" "$DR/compare/paired.jsonl"
WORKERS=6 python experiments/compare/opinion.py
```

Per-turn traces stay under the experiment's external work directory. The script checks both released weight hashes, the complete development control and the two test control totals.

## Outcome

On [28,972 common requests](comparison.json), the rule changed 2,297 decisions. With independent histories, 569 requests changed from failure to success and 766 changed from success to failure. The joint policy solved 18,171 compared with 18,368 for wireVSS alone. The paired change was −0.68 percentage points, with a 95% interval of −1.10 to −0.26. On the 1,392 additional identity and knowledge requests the change was +0.43 points, with an interval of −0.07 to +1.04. Keep this selector out of the demo.

## Split by reference domain

Run `python experiments/compare/opinion_domains.py` with the same environment after the comparison. It joins the saved test decisions to the original batches in order and checks the totals. No threshold changes. [Domain counts and paired intervals](domains.json) include all requests regardless of the domain selected by either model.

| Reference | Requests | wireVSS | Joint | Fixed | Broken | Change in points, paired 95% interval |
|---|---:|---:|---:|---:|---:|---|
| Drawing | 14,959 | 11,289 | 11,243 | 414 | 460 | −0.31 [−0.80, +0.18] |
| Dialogue | 14,013 | 7,079 | 6,928 | 155 | 306 | −1.08 [−1.57, −0.59] |

On the same current input and joint state, toolVSS alone succeeded where wireVSS failed on 404 drawing and 250 dialogue requests. These are local opportunities. The fixed and broken counts also reflect earlier differences in state. This split describes one joint policy. Running a selector only on one domain would change subsequent states and would require a fresh evaluation.
