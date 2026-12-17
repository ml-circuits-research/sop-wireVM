# Circuit review before training

We replayed the shared editor programs through the JavaScript providers and checked the inputs to all three strategies.<br>
The 60 selectable tools passed the contract sample. The reference checks covered 1,200 simulated sessions with prescribed actions.<br>
Wait for review before fitting weights or replacing the published demo. The [owner's plan](../../../PLAN.md) tracks the decision.

## What was verified

| Check | Evidence | Interpretation |
| --- | --- | --- |
| Migration | [Before](previous-effects.json) and [after](migration-effects.json) | Identical per-split digests across 936,314 training, 20,670 development and 29,097 test steps, including reconstruction and weak labels. |
| Scripted execution | [Contracts](runtime-contracts.json) and [parity](runtime-parity.json) | 516 requests, 1,032 snapshots and 516 execution circuits. All 15 conversation and 45 drawing calls were exercised. The Node run used the browser code. No generated program or neural inference was involved. |
| References | [Scenario control](provider-check.json) | 1,200 sessions across ten families. The provider executed 3,000 writes, 120 corrections and 595 drawing selections. Checks on findings covered 1,320 known answers, 120 missing answers and 120 ambiguities. |
| State isolation | [Length distribution and one complete example](sessions.json) | 13,679 reloads in 1,709 sessions with at least five requests. In 9,029 dialogue turns the drawing stayed unchanged. In 4,650 drawing turns the dialogue memory stayed unchanged. |
| Language and wire inputs | [Input audit](runtime-inputs.json) | The two wire strategies share teacher positions and arguments. FunctionGemma uses the same turns with a different target encoding. A presentation is one supervised turn, including repeated text under another initial state. |
| Interface commands | [Before](shortcuts-before.json) and [after](shortcuts.json) | The former help shortcut intercepted 9 of 28,972 requests. Restricting help to command words reduced this to zero. Explicit guide and layout commands are tested separately. |
| Generator extraction | [Checksums](generation.txt) | Preserved 155,374 base draws, 1,300 support strings and two streams of 91,959 editor draws each from revision `d146bef1`. These counts describe generator output before any validation or sampling for fitting. |

[The migration digest](outcomes.py) covers the session ID, turn, request, supplied SOP program, reply, scene, pending slot, focus, names, fact journal, last edit and turn index. Wire IDs, derived features and SVG bytes can change. The batch order and grouping are part of the digest. Agreement establishes preservation of earlier effects. A source program that was already wrong can pass.

The [reference control](provider_check.py) recreates the intended facts from [scenario choices](../references/sessions.py) made before choosing wording. It checks the selected entity, property, certainty, content, source turn and clarification candidates on the current provider. The original simulation also used these tools to screen examples. This is a regression test on those assumptions. It does not estimate real-world reference resolution. The separate board control replays the same 388 conversations and 1,352 requests on each of four starting boards. It compares all new traces, preserves the drawing and checks the originally expected reply.

## Data boundaries

The [manifest](dataset.json) pins the source edition and the executor. [The split audit](overlap.json) counts 895,889 supervised presentations, of which 165,398 repeat a conversation with another starting drawing. There are 466,629 distinct request texts. Another 40,425 steps reconstruct state without contributing a target. The old CSV columns containing observations and traces stay outside model inputs. [The batch check](../world/batches.py) poisons those columns and assembles real batches without an optimizer.

[WebMeet extraction](../web.py) used English patterns for weak supervision. Keep the 10,853 training presentations identifiable. Exclude the 140 development and 125 test cases from model selection and scoring. The separate [old transfer probe](../transfer.py) selected 68 of 1,500 requests with its own patterns. It is excluded entirely. An independently annotated transfer measurement remains open.

| Split | Requests | Sessions | Verbatim text seen at training | Seen after normalization | Entire session repeated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 20,530 | 12,638 | 4,521 | 4,522 | 0 |
| Test | 28,972 | 14,322 | 5,552 | 5,558 | 0 |

Session equality uses the source's serialized starting state and the ordered sequence of exact texts and programs. It can miss equivalent states with different IDs or equivalent programs. Reusing a question with a different owner or a different answer tests state dependence. The [future report](../dialogue/measure.py) separates normalized wording reuse for each expected first tool family. Group assignment uses reference actions only after inference. The denominators for unseen wording are 10,774 dialogue requests and 12,640 drawing requests. Related templates can still occur across splits.

## Choices to review

* The [session API and feature math](../world/#what-each-policy-can-see) describe one public observation per turn. The [shared adapter](../../../tools/session-runtime.mjs) calls the same JavaScript feature extractor for training. Only current syntax, active state and the already executed prefix enter a wire decision. The [prefix test](../../../tests/test_editor.py) compares every decision with separate stepwise execution. The toolLLM prompt exposes the raw request, board description, serialized active dialogue memory and the exact copyable handles from the current reading.
* [Observation settings](../../../worlds/editor/observations.json) name the projected reader roles. Paths encode evidence such as direction of a link. Classes let different labels share a feature. Both are design choices. Disable one switch at a time in separate editions after approval, keeping the scenarios, seed and number of updates fixed. Each switch changes features and preserves legal actions. The path visit budget limits work on graph expansion.
* [Scenario pools](../client-pools.csv) preserve blank weights, repeated names and order to keep the original deterministic draws. The [mix](../client-mix.csv) allocates greater coverage to operations with varying distances, dimensions or endpoints. The original amounts are heuristic. A controlled comparison with equal family exposure would test the sampling assumption. Template composition can still yield unnatural English.
* [Architecture](../policies.py) uses width 192 for three 64-wide heads, five causal blocks for wireVSS and 80 learned features per hash slot. A 16,384-row table limits memory and allows collisions. Each fixed role and value vector has 1,024 bipolar components. The dimensions are inherited browser-size choices with no optimality claim.
* [Wire optimization](../wire_fit.py) keeps the existing AdamW rates of 0.0016 and 0.0008 with 300 warmup updates. [FunctionGemma](../gemma_fit.py) keeps 0.00005 and freezes the shared token table to reduce updates and optimizer memory. These are starting values, with checkpoint selection on development loss. No sensitivity study was run.
* [Capacity](../../../worlds/editor/limits.json) separates 256 dynamic wire positions, 12 actions, 4,096 temporary wires and 2,048 tokens including room for 384 program tokens. A dynamic position can be an observation, an executed step or a decision marker. A saved session has its own graph with private history. Large active graphs can still exceed the input budget. The six named size presets between 0.55 and 1.75 are renderer choices for relative size commands.

## Reproduce without training

Use an environment with the repository dependencies and the sibling soplang-nlu checkout. The replay needs the frozen reference stream in `$DR/reference-dialogue/stream.csv.gz`, the assistant dataset modules under `../sop-llm-dataset/dataset`, the WordNet source and the pinned FunctionGemma tokenizer. For a fresh reconstruction of the old stream use the [source procedure](../references/#reproduction) at `5bf478a3`, up to `references/verify --install`. The Node parity fixture imports the portable parser from `demo/dist/build/nlu/`. The following commands use the same scripts as the local Pworker CPU jobs. Run them from the repository root.

```sh
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/editor:experiments/editor/paraphrases:$PYTHONPATH"
export WIREVM_EDITOR_VERSION=2
N=experiments/editor
python "$N/circuits/manifest.py"
python tools/check-collections.py
npm test
editor_check() { python "$N/conversation_run.py" circuits "$@"; }
editor_check state/control
editor_check dialogue/smoke --fixture
editor_check replay
editor_check world/contracts
editor_check world/batches
editor_check circuits/generator_check
editor_check circuits/provider_check
editor_check references/boards
editor_check circuits/shortcuts
editor_check circuits/overlap
editor_check circuits/sessions
editor_check circuits/outcomes
editor_check world/inputs
```

Run `references/boards` without a model argument for the provider check. The generated reports land in `$DR/circuits`. Only reviewed summaries belong here. [The preflight check](../shared.py) verifies the manifest, older effect digest, input counts, covered tools, browser parity and session reloads before fitting. A new digest requires fresh reports. The separate owner review is still pending.
