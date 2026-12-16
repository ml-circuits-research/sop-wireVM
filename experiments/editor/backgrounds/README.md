# Does the drawing change the interpretation of a pronoun?

Changing only the board in the [previous comparison](../references/comparison/) could turn a grounded answer into an unrelated reply.<br>
After retraining, toolVSS obtained 170 of 192 grounded single-person answers on the demo board, up from zero. The eight-node result fell from 181 to 173.<br>
Keep this as a controlled regression result. A pass on these two question forms cannot establish general conversation quality.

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
