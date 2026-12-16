# Does the drawing change the interpretation of a pronoun?

Changing only the board in the [previous comparison](../references/comparison/) could turn a grounded answer into an unrelated reply.<br>
We replayed 165,398 training turns with varied initial boards. All calls, syntax, input evidence, tool traces and replies were preserved.<br>
Compare the trained policies on identical board interventions, the original mixed test and the independent role questions before deciding what to ship.

[The overlay](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-board-context-v1) replaces initial scenes in training sessions that contain only supervised dialogue actions. Each of the 107,498 scenes gets a deterministic draw from zero to eight nodes. The generator samples among frequent node labels and colours found in the first 20,000 training sessions. It uses neither role identities nor evaluation dialogues. This prevents the original simulation from always pairing reference-only requests with an eight-node scene. Sessions containing drawing calls and context-only examples are unchanged. Some associations between drawing actions and particular boards can therefore remain.

The [counts and stream digest](dataset.json) identify 730,491 supervised training rows in their original order. Input lengths affect batching, so a fixed shuffle seed and update count do not guarantee identical minibatches. Development and test examples remain unchanged, including the original board. The role and board probes are separate. Score all of them on the same weights, including the four boards in [boards.py](../references/boards.py). Do not select an epoch by the repeated test results. The extra panel is a regression test after the original issue was discovered.

## Reproduction

First reconstruct [the reference edition](../references/). Use the same Pworker environment and local WordNet source. Each command submits a job. Wait for success before using its output.

```sh
N=experiments/editor
board_job() { bash "$N/paraphrases/submit.sh" "backgrounds-${1//\//-}" "$N/conversation_run.py" backgrounds "$@"; }
board_job backgrounds/prepare --rebuild
board_job caches
board_job wires
board_job roles toolVSS wireVSS
board_job probes toolVSS wireVSS
board_job parity
board_job typed
```

Without `--rebuild`, preparation draws boards deterministically and verifies the published manifest. Reconstruction with `--rebuild` uses the published CSV values directly. Neither path reinterprets the original wording. The original FunctionGemma training consumes the earlier edition. A run using this edition must be recorded separately.
