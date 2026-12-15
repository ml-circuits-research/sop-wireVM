We tested whether toolVSS can learn to choose among 26 replies from SODA.<br>
The original mix reproduced 990/1,630 reference replies but used only three variants.<br>
Keep learned selection as a component and do not treat phrase matching as chat quality.

## E39 · Do earlier turns help select a variant?

The options tool supplies every checked formulation, with its syntax wires,
in an order randomized by source item and turn. This catalog comes from E38.
The current response and its category are hidden. The policy can see the
candidate group names. There is no tone classifier on the input. The picker
is the only free decision in this isolated experiment. Calling a service,
issuing a factual claim or changing memory is outside this menu.

Training uses 10,136 single-sentence SODA transitions in modules 0–119.
Modules 120–144 supply 1,630 turns after excluding normalized prompts seen
in training. For each earlier turn we retain the last sentence, up to two
turns. Inputs use the cached spaCy readings, candidates use rVSS. The
primary measure is exact decoded variant selection against a single recorded
continuation. Other variants can be equally appropriate. The panel is drawn
only from replies already in the bank. It contains 896 clarification cases
and 543 why questions. It is unsuitable for evaluating general conversation.

| Condition | Exact / 1,630 | Same family / 1,630 |
|---|---:|---:|
| Most common training response | 866 | 896 |
| Different session history | 933 | 952 |
| Original history | 990 | 1,009 |
| E40, uniform family sampling | 509 | 530 |

[Matched evaluation](results.json) rotated prior histories across sessions
while keeping user prompt and candidate order fixed. The available history
changed in 1,210 trials. The paired exact gain on the whole panel was
3.50 percentage points, 95% session bootstrap interval 1.60 to 5.52.
The original policy returned the two most common questions 1,614 times.
The [closed-loop rerun](execution.json) executed the chosen action and final
rendering with no reference input. Both models' runs passed the
[native check](native.json).

## E40 · Does equal family sampling fix concentration?

[balanced.py](balanced.py) changes only the sampling distribution at the
same 5 × 10,136 presentations. Uniform sampling increased the number of
distinct outputs from 3 to 15 and raised mean family recall from 13.4% to
25.9%. It reduced exact match to 509. Some groups have only one or two
test cases. The [result](balanced.json) does not support using this policy
as a default. The aggregate file uses half-precision cached feature rows.
Full-precision serving changed one balanced choice without changing exact hits.

## Reproduction

After E38, run from the repository root. Source attribution and license are
in the [dataset repository](https://github.com/ml-circuits-research/sop-llm-dataset).

```sh
export PYTHONPATH=.:experiments/e38_dialogue:experiments/e37_planning OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
E=experiments/e39_options
mkdir -p ../external-data/wirevm/e39
python "$E/data.py"
python "$E/train.py"
python "$E/balanced.py"
python "$E/execute.py"
node experiments/e38_dialogue/verify.mjs <../external-data/wirevm/e39/runs.jsonl
```
