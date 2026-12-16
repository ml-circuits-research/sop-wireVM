# Structured state as the only memory

We removed all earlier turns from the three editor policies and recompiled outstanding link questions with the missing endpoint recorded.<br>
In the 1,200 graph simulations toolVSS completed 787 sessions and wireVSS completed 834. The only pronoun test asked about colour in three ways.<br>
Keep these runs as a control. Use the [reference edition](../references/) for further training, including FunctionGemma.

## What the tools carry

A link clarification records which end is absent, the stable ID of the known endpoint and any alternatives. In a demonstrated ambiguous link the previously annotated final edge gives the training label for the missing side. This is offline supervision. At inference a policy must predict that side in its question before the user answers. The [completion operation](../../../schemas/tools/completion.sop) accepts only the chosen node. It checks membership when alternatives were offered and builds the edge. A missing direction, a stale node or a choice outside the offered set cannot complete the operation.

No prior text or syntax is visible to the policies. The UI still supports review and export. Undo and redo are operations on board snapshots. The dialogue ledger stores facts with source turn, speaker and polarity. Superseded facts remain available for accountability. The model input contains current values only.

## Evidence

| Free run after six passes | toolVSS | wireVSS |
|---|---:|---:|
| Earlier requests solved out of 13,213 | 11,752 | 12,321 |
| Complete graph sessions out of 1,200 | 787 | 834 |
| Correct recorded changes out of 3,226 | 2,386 | 2,561 |
| Answers or clarifications supported out of 3,321 | 2,837 | 2,811 |
| Narrow pronoun test out of 150 | 148 | 150 |

[toolVSS records](comparison/toolVSS.json) · [wireVSS records](comparison/wireVSS.json) · [Execution parity](checks.json) · [Compact controls](../../../models/editor/state/)

The [published overlay](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-state-v1) replaces affected rows in the frozen dialogue stream. All 19,719 states that contained earlier syntax were recompiled. All 96,198 turns in affected sessions were replayed with the same displayed response and SVG digest. Recomputing current literal evidence also changed 140 test inputs that used an older serialization. [Counts and fingerprints](dataset.json) and [replacement manifests](overlay.json) distinguish these from additional examples. This change combines input and tool changes, so the earlier scores do not isolate a causal effect of removing history.

## Run

Activate the WireVM Python environment. From the repository root, start with the [combined archive](../dialogue/) and its verified local stream. To reconstruct those immutable archives from scratch, use the data-only commands at [36fecb9c](https://github.com/ml-circuits-research/sop-wireVM/tree/36fecb9c/experiments/editor/dialogue) through the installation of the dialogue stream. Then return to the current revision. No earlier training run is needed.

```sh
N=experiments/editor
state_job() { bash "$N/paraphrases/submit.sh" "state-$1" "$N/conversation_run.py" "$@"; }
state_job state/build
state_job state/control
state_job caches
state_job wires
state_job parity
```

Wait for a successful Pworker result between steps. `state_job state/build --publish` verifies or writes the immutable replacements. Control fixtures deliberately vary input wording independently of the forced tool call to test isolation. They do not measure language understanding.
