# Comparing tool selection and executed results

We compared three policies trained on the same 345,324 editor-v2 requests, testing 13,213 turns from 12,047 sessions with 12,361 distinct normalized texts.<br>
toolLLM solved the most individual requests. wireVSS completed 98 of 128 separate goal-driven dialogues, compared with 70 for toolVSS and 62 for toolLLM.<br>
Keep the deployed weights unchanged. All three candidates have important gaps. The [wording extension](../../paraphrases) and replacement training boards postdate these runs.

## Results on the same requests

The [scoring controls](controls.json) check whether pointing the wrong way or assigning a name to the wrong owner fails despite a matching confirmation. A different operation that removes the intended arrow passes. Scores below include refused requests. A correct first tool is only one step towards the result.

| Measure | Denominator | wireVSS | toolVSS | toolLLM |
| --- | ---: | ---: | ---: | ---: |
| First operation | 13,213 | 98.26% | 98.85% | 97.93% |
| All operations in order | 13,213 | 96.47% | 98.33% | 97.93% |
| All operations and arguments | 13,213 | 88.71% | 89.34% | 88.88% |
| Request solved | 13,213 | 11,388 (86.19%) | 11,404 (86.31%) | 11,744 (88.88%) |
| Entire recorded session solved | 12,047 | 88.67% | 88.80% | 87.81% |
| Multiple calls, request solved | 3,440 | 88.89% | 89.97% | 95.44% |
| Visible result on edit turns | 9,524 | 94.89% | 94.74% | 89.46% |
| Names and recall | 606 | 68.98% | 68.98% | 99.83% |
| Spoken response family | 2,030 | 61.82% | 63.35% | 77.14% |
| Unwanted edits | 3,689 | 5 | 3 | 0 |
| Unexpected clear | 13,189 | 0 | 0 | 0 |
| No usable output from the proposed program | 13,213 | 136 | 140 | 165 |
| Separate dialogues solved at every step | 128 | 98 | 70 | 62 |

[Counts and timings](results.json) · [Paired confidence intervals](paired.json) · [30 blinded language samples](blind.md)

The difference in success for toolLLM versus toolVSS is +2.57 percentage points (95% interval +1.52 to +3.62). For the 8,471 turns with a previously unseen masked wording the difference is +0.45 points (−0.69 to +1.63). On the 5,076 additional studio turns all three are near 80.3%. The same total hides opposite failures. For example, toolLLM solves all 552 studio session turns and each of the other policies scores zero. An initial name reversal propagates to later requests, including otherwise correct edits. See [the earlier state analysis](../). On 553 layout requests toolVSS solves 479, toolLLM 399 and wireVSS 316. The language-family metric cannot establish that a reply is natural.

## Choosing the right arrow

The [original generator](../../revision_clients.py) makes three arrows but only asks about the first two. Of 1,454 connection edits, 727 require the first arrow and 727 require the second. toolLLM chooses the right operation throughout and points it at the first arrow every time. On the same board, asking for a different destination therefore fails half the time. The model sees both node names and edge endpoints.

We kept each sentence and exchanged the destination label with the third destination. The tools reevaluated the intended edit on that board. These are 1,454 paired diagnostic changes to existing examples. They are excluded from the main denominator. [Inference before browser compression](edge-bindings.json) uses the same fitted checkpoints as the main test, before browser compression.

| Intended arrow | wireVSS | toolVSS | toolLLM |
| --- | ---: | ---: | ---: |
| First or second, original scene | 1,454 | 1,366 | 727 |
| Third, changed scene | 1,424 | 1,362 | 0 |

We then created an [optional replacement module](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-connection-order-v1). In the original training scenes the requested arrow positions occurred 12,916, 12,915 and zero times. The replacement independently shuffles insertion order and the physical position of the destination. All nine combinations occur and the target counts are now 8,614, 8,578 and 8,639. The [25,831 training rows](connection-order.json) replace the same number of original rows. Every changed call was regenerated, executed and schema checked. [All 529 applicable paraphrases](connection-wordings.json) replayed using the replacement references. No fitted result here uses this replacement. It cannot establish whether the positional bias in the data was the only cause.

## Speed and browser check

On NVIDIA GB10, running the main test took 36.1 seconds for wireVSS, 35.0 for toolVSS and 234.7 for toolLLM. The [unbatched measurements](latency.json) show median and 95th percentile milliseconds for inference including execution. wireVSS took 4.86 and 8.76, toolVSS 3.42 and 6.38, toolLLM 183 and 518. These numbers exclude reading speech or running the syntax reader. [Training FunctionGemma](gemma-fit.json) took 9,240 seconds across two epochs.

In local Chromium with the compact models, [the same command](input-paths.json) gave the same program through typing, simulated recognition and Translated. Direct is a reference that bypasses inference. All models handled “arrange all nodes in a grid”. All failed “grid layout”. For “arrange all nodes in a tree” the results were a circle, a column and a tree, respectively. [Movement and resizing](gesture-language.json) worked for 12 gestures with both absolute and relative phrasing per model. Physical microphones were outside this test.

The [toolLLM export](../../../../models/editor/revision/toolLLM) in Chromium solved 115 of 128 first-turn development requests against 120 for the uncompressed model. Ten previous successes failed and five previous failures passed. This [separate deployment check](compression-report.json) measured a median of 1.50 seconds and a 95th percentile of 2.56 seconds with a local browser and software inference. The ZIP sizes are 4,018,602 bytes for wireVSS and 2,144,026 for toolVSS plus a shared 12,722-byte catalog. The four toolLLM ZIPs total 183,675,062 bytes.

## Effect of wording

In the paired wording check, the same scenes and reference effects led to **4,078 versus 5,072** successful turns for [wireVSS](wireVSS-wording.json), **4,071 versus 4,987** for [toolVSS](toolVSS-wording.json) and **4,078 versus 4,348** for [toolLLM](toolLLM-wording.json), out of 5,075. The two smaller policies ran on CPU here, and toolLLM on GPU. With familiar phrasing toolLLM chose the right first operation on all 5,075, yet failed 727 requests. The withheld wording comes first. One coordinate variant failed reference replay and was excluded from both sides. Of the retained requests, 4,703 have different text. The other 372 are shared turns in the two sets of sessions. The results include carry-over from earlier turns. In particular an incorrect introduction affects the next questions.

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
python "$N/third_edge.py" --all
# Rebuild the optional training-only replacement and verify the wording overlay
bash "$N/paraphrases/submit.sh" target-coverage-training "$N/connection_order.py"
# After that job has completed
bash "$N/paraphrases/submit.sh" bindings-and-wordings "$N/paraphrases/replay_connections.py"
python "$N/paired_wording.py" prepare
for mode in wireVSS toolVSS toolLLM
do
    python "$N/paired_wording.py" "$mode" cuda
done
```

The main loop measures batched decisions plus execution, reference replay and scoring. It excludes setup, loading initial boards and the separate dialogue panel. The single-request benchmark uses the same 100 hash-selected first turns for all three models after five warm-ups. Neither figure measures dictation, rVSS parsing or browser UI time. Confidence intervals use 10,000 paired session resamples conditional on the fixed fitted models. Template repetition reduces the independence of the observations.
