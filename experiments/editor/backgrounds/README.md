# Does the drawing change the interpretation of a pronoun?

Changing only the board in the [previous comparison](../references/comparison/) could turn a grounded answer into an unrelated reply.<br>
After retraining, toolVSS obtained 170 of 192 grounded single-person answers on the demo board, up from zero. The eight-node result fell from 181 to 173.<br>
Keep the previous public model. The full result regressed and the new policy edited drawings more often during dialogue.

## First comparison

We reran the [identical panel](../references/people.json) with the [previous model](../references/comparison/toolVSS-boards.json) and [retrained toolVSS](comparison/toolVSS-boards.json). Both used the same WordNet lookup and the same tool implementation. The board in the demo row contains Client, API and Cache in the starting colours. This is a local test of full-precision weights, independent of the deployed version.

| Board | One person before / 192 | After / 192 | Two people, correct clarification before / 192 | After / 192 |
| --- | ---: | ---: | ---: | ---: |
| Original eight nodes | 181 | 173 | 179 | 177 |
| First three of those nodes | 0 | 172 | 15 | 179 |
| Demo board | 0 | 170 | 0 | 178 |
| Empty | 0 | 170 | 0 | 179 |

On the demo board, 13 out of 192 ambiguous requests still elicited an assertion. With no person, the four controls produced “I don’t know that yet.” on every board. None had the correct evidence path. In one trace, the model looked up a role literally called “their”. This is a remaining error even though the answer sounds reasonable. In contrast, the single-lawyer example now resolves “their” to the person named Joyce on all four boards.

The earlier model failed after the input changed with weights fixed. That observation tests sensitivity to irrelevant state. Catastrophic forgetting would require evidence that further training displaced a previously learned skill. The retrained checkpoint here starts from scratch.

## Main test before adding WordNet

Both policies were trained from scratch on the same number of requests, with six passes. Development loss selected [epoch 5 before](../references/comparison/toolVSS-fit.json) and [epoch 2 after](comparison/toolVSS-fit.json). Both use their own state. This comparison measures the two selected checkpoints, not a pure causal effect of one feature. For example, varied input lengths also change minibatch composition.

| Measure | [Previous toolVSS](../references/comparison/toolVSS-total.json) | [Varied boards](comparison/toolVSS-total.json) |
| --- | ---: | ---: |
| Requests completed / 29,097 | 21,301 (73.2%) | 19,785 (68.0%) |
| Correct requested board effects / 12,877 | 12,688 | 12,431 |
| Unrequested drawing edits during dialogue / 14,013 | 1 | 51 |
| Grounded answers / 5,013 | 3,644 | 3,375 |
| Correct updates through a pronoun / 240 | 56 | 3 |
| All steps in separate drawing panel / 128 | 82 | 102 |

The [per-family results](comparison/toolVSS.json) and [previous scores](../references/comparison/toolVSS.json) locate 959 of the 1,516 additional missed requests in the 5,275 reference turns. Mistakes limited to the type in executed writes rose from 874 to 1,342 on these turns. The main test and the supplementary role panel have different vocabularies and requests. The main test covers a much wider range of actions.

## Main dialogue sessions with the same role lookup

The [previous](../references/comparison/toolVSS-lexicon.json) and [new](comparison/toolVSS-lexicon.json) models also ran the 15,884 dialogue and mixed turns with the same optional WordNet catalog. Among 1,200 reference sessions, complete success fell from 768 to 586. Correct updates through pronouns fell from 165 to 123 of 240. Assertions when there was no unique person rose from 16 to 84 of 240. In the separate 1,200 initial sessions, complete success fell from 815 to 777. The higher score on the short board intervention does not establish a better assistant.

Keep both results. Do not promote this toolVSS checkpoint. No further training variation is justified by the small panel alone.

## Training data

[The overlay](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-board-context-v1) replaces initial scenes in training sessions that contain only supervised dialogue actions. Each of the 107,498 scenes gets a deterministic draw from zero to eight nodes. The generator samples among frequent node labels and colours found in the first 20,000 training sessions. It uses neither role identities nor evaluation dialogues. This prevents the original simulation from always pairing reference-only requests with an eight-node scene. Sessions containing drawing calls and context-only examples are unchanged. Some associations between drawing actions and particular boards can therefore remain.

[The cache comparison](check.json) verified identical next-operation labels for both VSS policies and identical program tokens for FunctionGemma. Of the 165,398 recomputed training turns, 165,394 actually changed the serialized prompt. All 20,670 development inputs stayed identical.

The [counts and stream digest](dataset.json) identify 730,491 supervised training rows in their original order. Input lengths affect batching, so a fixed shuffle seed and update count do not guarantee identical minibatches. Development and test examples remain unchanged, including the original board. The role and board probes are separate. Score all of them on the same weights, including the four boards in [boards.py](../references/boards.py). Do not select an epoch by the repeated test results. The extra panel is a regression test after the original issue was discovered.

## Reproduction

First reconstruct [the reference edition](../references/). Use the same Pworker environment and local WordNet source. Each command submits a job. Wait for success before using its output.

```sh
N=experiments/editor
board_job() { bash "$N/paraphrases/submit.sh" "backgrounds-${1//\//-}" "$N/conversation_run.py" backgrounds "$@"; }
board_job backgrounds/prepare --rebuild
board_job caches
board_job backgrounds/verify
board_job wires
board_job roles toolVSS wireVSS
board_job probes toolVSS wireVSS
board_job parity
board_job typed
```

Without `--rebuild`, preparation draws boards deterministically and verifies the published manifest. Reconstruction with `--rebuild` uses the published CSV values directly. Neither path reinterprets the original wording. The original FunctionGemma training consumes the earlier edition. A run using this edition must be recorded separately.
