# Comparing tool selection and executed results

The main comparison uses 13,213 requests from 12,047 editor-v2 test sessions with 12,361 distinct normalized texts. The separate panel has 128 goal-driven dialogues.<br>
The [scoring controls](controls.json) confirm that an opposite arrow or wrong name owner fails despite a matching confirmation. A different operation that removes the right edge passes.<br>
Keep the base training data fixed for all three models. Measure the effect of [new training wordings](../../paraphrases) separately.

## Effect of wording

In the paired CPU check, the same scenes and reference effects led to **4,078 versus 5,072** successful turns for [wireVSS](wireVSS-wording.json) and **4,071 versus 4,987** for [toolVSS](toolVSS-wording.json), out of 5,075. The withheld wording comes first. One coordinate variant failed reference replay and was excluded from both sides. Of the retained requests, 4,703 have different text. The other 372 are shared turns in the two sets of sessions. The results include carry-over from earlier turns. In particular an incorrect introduction affects the next questions.

These are the same fitted weights on both sides. The familiar version reuses training constructions and may repeat training text. The exercise isolates sensitivity to how people express the task. It cannot establish how well augmented training will work.

## What counts

* Every request starts from the model's own preceding committed edits or refusal. A separate copy follows reference actions and checks the frozen reference trace, answer, state hash and SVG hash. Rendering, checking the SVG and halting are common runtime steps. These steps earn no tool-selection points.
* `first_tool` compares the first proposed operation. `tool_sequence` checks names of all proposed operations in order. `tool_arguments` additionally checks the identifiers and typed values of all arguments, independent of key order, retaining the order under repeated keys. There is one vote per request. An invalid argument can be proposed for the correct operation. A malformed program that cannot be parsed earns no operation credit. Full comparisons keep refusals in the denominator.
* `success` requires execution with a nonempty answer and the intended result, allowing equivalent programs. It compares all visible objects and properties, the selected object, chart, pending question and assigned names. A different query with the same output on that particular board may pass. Passing does not prove general understanding. For a pure spoken reply we check the response family only. Ask a human about fluency using the blind sheet.
* `board` isolates the visible drawing on edits. `unwanted` counts edits where none was expected. `unexpected_clear` counts committed clear operations where no clear was requested, including turns that called for a different edit. `complete` requires success at every turn. For multiple interpretations see the separate 128-task panel. A client may answer a clarification there, so request totals may differ.
* In [wording.csv](wording.csv) we count text forms after replacing literal values, numbers and potential board labels with markers. This is an approximation. A label can also be an ordinary word. Tools overlap within multi-call requests. The optional control changes wording only on the ten extra modules and checks for identical executable reference effects before comparison. A familiar wording may have been observed during training. This is a diagnostic and cannot be added to the test total.

## Reproduction from trained checkpoints

Run from the repository root with the local prerequisites described in the [editor guide](../../README.md). The rVSS readings are frozen in the dataset, which must be present beside the repository. The published demo and its interface shortcuts never run during this comparison.

```sh
source experiments/diagram_dialogue/env.sh
export WIREVM_EDITOR_VERSION=2 HF_HUB_OFFLINE=1
N=experiments/editor
python "$N/check_scoring.py"
python "$N/wording_audit.py"
for mode in toolLLM wireVSS toolVSS
do
    python "$N/compare.py" "$mode" test cuda
done
python "$N/compare_all.py"
python "$N/latency.py"
python "$N/paired_wording.py" prepare
for mode in wireVSS toolVSS toolLLM
do
    python "$N/paired_wording.py" "$mode" cuda
done
```

The main loop measures batched decisions plus execution, reference replay and scoring. It excludes setup, loading initial boards and the separate dialogue panel. The single-request benchmark uses the same 100 hash-selected first turns for all three models after five warm-ups. Neither figure measures dictation, rVSS parsing or browser UI time. Confidence intervals use 10,000 paired session resamples conditional on the fixed fitted models. Template repetition reduces the independence of the observations.
