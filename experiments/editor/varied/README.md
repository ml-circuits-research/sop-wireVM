# Editor with additional training language

Three trainers consume 447,841 supervised turns from the [same stream](dataset.json).<br>
On 13,213 requests, wireVSS rose from 86.19% to 89.49% and toolVSS from 86.31% to 88.89%.<br>
Keep the editor as a control. Test explicit dialogue state on mixed turns before recommending a release.

## Data and interpretation

The base metadata in dataset.json (domains, distinct messages, sessions, rejection counts) describes the original partition. The training block identifies the overlays and the total supervised turns. There are 345,324 base turns with 25,831 connection boards replaced in place and 102,517 distinct [wording additions](../paraphrases) covering 11,609 original turns. 40,425 history rows restore state and have zero training weight. Literal evidence includes components of multiword strings. Changes measure all three interventions together.

[Lengths](comparison/lengths.json) count words by token, editing operations by their tool types, and sessions on base rows. Of 344,812 requests with a drawing call, 67,701 use at least two editing operations and only 571 have at least twenty words. No drawing test request reaches twenty words. 103,029 other turns comprise 79,292 speech choices, 17,921 name requests and 5,816 recalls. [Wording](comparison/wording.csv) counts 380,975 normalized requests and 214,576 masked forms. These are proxies for language variety.

[wireVSS changes](comparison/wireVSS-change.json) and [toolVSS changes](comparison/toolVSS-change.json) use paired session resampling of fixed models. The 128 separate interactive goals yielded 101 successes for both, previously 98 and 70. These tests informed development. Training loss selects no checkpoint. Selection uses development loss only.

## Two additional checks

The [frozen inputs](transfer/frozen.json) were selected before running the policies. Source checkout `webmeet-dataset` aa5035690bdcf85b6e7fd1122ed1bc55f5a618cb. No new text was supplied to training by either check.

* From 1,500 crowd-written [MagicBrush instructions](https://huggingface.co/datasets/osunlp/MagicBrush) (Zhang et al., NeurIPS 2023, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), 72 matched simple editor operations and four were excluded as ambiguous or no-ops. Use the exact text with the described noun as a simulated object label, two distractors and three target positions. Score deletion or colour with the whole remaining board preserved. Each updated VSS passed all three positions on 53/68 texts. These prompts and labels were both selected by a fixed English grammar. This historical diagnostic cannot establish generalization to ordinary requests. It is excluded from current evaluations.
* 120 synthetic pairs of 12 requests change just one earlier selection, user name or assistant name. The later commands are identical within each pair. Run each model on its own history. Score the final requested detail on both sides of a pair separately from passing every step. The strict check includes selection, an unchanged board on name turns, correct stored names and short exact name responses after normalization. "Who am I?" can have other reasonable answers. Results measure specified tasks, not subjective fluency.
* [Scripted calls](transfer/scripted-varied.json) pass all 240 mixed runs. [wireVSS](transfer/varied-wireVSS.json) and [toolVSS](transfer/varied-toolVSS.json) each pass zero complete runs. [Prior toolLLM](transfer/base-toolLLM.json) passes 36. The three sets of forty use repeated structures and artificial names. Earlier observed results are diagnostic once used to design another model.

## Reproduce

From the repository root with the Python environment activated, use the [verified overlays](../paraphrases/README.md). Wait for each Pworker job to succeed before its dependents.

```sh
N=experiments/editor
submit() { bash "$N/paraphrases/submit.sh" "$@"; }
varied() { submit "varied-$1" "$N/varied_run.py" "$@"; }
submit varied-stream "$N/paraphrases/build_varied.py"
for task in wording_audit lengths wire_data gemma_data wires release language compare-all; do
  varied "$task" # run individually, waiting for completion
done
varied before_after wireVSS toolVSS toolLLM
varied transfer freeze
for task in scripted toolVSS wireVSS toolLLM; do
  submit "base-$task" "$N/transfer.py" "$task"
  varied transfer "$task"
done
```

The [browser input diagnostic](comparison/input-paths.json) compares the same text as a typed request, simulated dictation and a translated board command. [Gesture tests](comparison/gesture-language.json) compare the result of each generated sentence with the direct gesture. Use the local candidate and the two browser scripts described in [the comparison](../revision/comparison).
