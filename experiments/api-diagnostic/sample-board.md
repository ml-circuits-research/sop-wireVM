# Terra on short drawing and identity requests

On 18 December 2026, Terra matched the expected reply and saved world on **12 of 14** original English requests.
Eight of ten drawing requests and all four identity requests passed. Thirteen transactions committed.
The two misses separate an avoidable clarification from a missing argument for a plural shape.

This small diagnostic is a holdout. No training, model selection, provider prompt tuning or owner messages were involved. The executor used the demo's 66 operations, `sop-result` protocol, real rVSS and one model decision at a time. Each case starts from the comparison page's blue Client, teal API and orange Cache. Additional setup was executed independently using the prescribed calls in [the script](sample-board.mjs). Terra received only the current request and public world, including completed calls within that request. Setup text, desired outcomes and reference programs stayed private.

## All public requests

| # | Additional setup | Request sent to Terra | Observed result |
|---|---|---|---|
| 1 | None | Please add two new nodes. | Asked “What name should I use?” and added neither node |
| 2 | None | Place two stars on this diagram. | Rolled back at the operation limit |
| 3 | None | Place a star on the diagram. | Added Star |
| 4 | None | Add a pair of star shapes. | Added Star and Star 2 |
| 5 | None | Put a star called Vega on the diagram. | Added and named Vega |
| 6 | 5 | Draw an arrow from Vega to Cache. | Linked Vega to Cache in the requested direction |
| 7 | None | Arrange everything in a hub layout. | Applied hub to all three nodes |
| 8 | 5 | Undo the last edit. | Removed Vega and preserved redo |
| 9 | 5, 8 | Redo the edit. | Restored Vega |
| 10 | “Select the API node.” | Rename it to Quartz. | Renamed API to Quartz |
| 11 | None | My screen name is Comet. | “Your name is Comet.” |
| 12 | 11 | Your name is Orbit. | “My name is Orbit.” |
| 13 | 11, 12 | Remind me of my name. | “Comet.” |
| 14 | 11, 12 | What name did I give you? | “Orbit.” |

These are independent probes with controlled prerequisites. They do not measure whether the model could maintain the whole sequence on its own. A strict match requires a successful control and model transaction, identical serialized world and identical visible reply. Both misses were also checked by reading the actual actions and results.

## Feasibility

**Two nodes.** Two consecutive calls to `tool.draw-shape shape=$p.node` produced Node and Node 2. The model chose `tool.draw-ask problem=$issue.name`. A request for names makes conversational sense, but the edit was feasible without another turn.

**Two stars.** rVSS retained `syntax.nominal dependent="two" head="stars"`. The available literal values included `stars` and `two stars`. Neither identifies the catalogue shape `star`. No public singular star value or existing star to copy was available. A prescribed `tool.draw-shape shape=$literal.stars` failed with “Unknown shape”. Terra alternated the two plural values for twelve rejected attempts, then reached the transaction limit. The executor left the board intact. In request 4 the reader exposed `literal.star` and two successive shape calls succeeded. The evidence points to the handling of shape values between the reader and drawing tool, alongside repeated failed decisions.

## Local policies on the same inputs

The [local replay](results/sample-board-local.json) checks the preflight hash, verifies each archive and uses the identical request, syntax and starting SOP state before calling either policy. No generated text or provider is involved at prediction time.

| Policy | Exact state and reply, out of 14 | Diagram cases with the intended visible scene and focus, out of 10 | Names, out of 4 |
|---|---:|---:|---:|
| Terra | 12 | 8 | 4 |
| twice-wireVSS | 7 | 4 | 4 |
| linked-toolVSS | 7 | 4 | 4 |

The second case lacks an executable plural target. It is a failure for all three, even though doing nothing can match the rolled-back state. In case 5 both local policies use node creation and shape assignment to make the right named star. The prescribed path creates the shape and renames it. The different receipts and saved worlds cost one strict point per local policy. Case 6 shows why reply matching alone fails. Both local policies emitted the expected receipt but chose a different start node for the arrow. Case 7 elicited a clear proposal from wireVSS. Case 10 elicited a reset proposal from toolVSS. These isolated predictions were scored before the interactive UI confirmation step.

Run `node experiments/api-diagnostic/sample-board-local.mjs "$O"` after the cached trials below. The trace file contains no owner data. This small diagnostic was constructed to investigate reported failure types and cannot estimate overall product quality.

## Reproduction and accounting

The preflight manifest SHA-256 was `56a687de32639f74f341d5e9960cf13854b04417affc7326ecb085ed99db3c34`. It covers the prompts, controls, sample board, policy and runtime fingerprints, including soplang-nlu at `3ff239f1623f1d8fd6c1b5e6dbb63a859896db19`. The registered pworker job `job-51afecdc4981` ran `openai:openai-terra:gpt-6.1-terra`. It completed 35 provider exchanges for **USD 0.056875** with 97,450 input tokens (44,870 cached) and 411 output tokens. The decision tape contains 44 choices including nine exact local reuses. Repricing every choice as a fresh exchange would count the same replies twice.

The following commands use the external references-round directory in the [diagnostic environment](README.md). Replay refuses any cache miss and compares prompts, actions, snapshots, outputs and usage. All 14 replays passed. Only run the paid path for a separately authorized fresh measurement, with a fresh external folder, a registered job, a provider cap of USD 0.20 per call and provider retries disabled.

```bash
D=experiments/api-diagnostic/sample-board.mjs
O="$R/terra-sample-board"
nice -n 15 node "$D" "$O" check
# Paid run used once, with the registration stored in "$O/job.json"
# nice -n 15 node "$D" "$O" paid
nice -n 15 node "$D" "$O" replay
```
