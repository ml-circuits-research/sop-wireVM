# Shared dialogue and diagram calls

The [current review](circuits/) checks the shared session engine and inputs before training.<br>
With supplied programs the 60 tools passed the contract sample. The three new policies are still awaiting training.<br>
Use the [shared simulator](world/) with the [versioned recipes](circuits/). Earlier comparisons below use older contracts.

## Earlier policy measurements

We replayed 370,865 requests from the expanded set and compared three policies on 13,213 test requests.<br>
toolLLM solved 88.9% of requests, toolVSS 86.3% and wireVSS 86.2%. On a separate set of 128 goal-driven dialogues, wireVSS completed 98, toolVSS 70 and toolLLM 62.<br>
Keep [the public models](selection/README.md) separate from [the local candidates](revision/comparison/). [Training on the wording and board variants](varied/) adds two tests of transfer.

## Original editor-v1 experiment

[Execution results and browser tests](results.md) · [Paired estimates](comparison.json) · [Blind sample](blind.md) · [Individual gesture predictions](gesture-language.csv)

[Dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-v1) · [Design](protocol.md) · [Counts and hashes](dataset.json) · [Contracts](../../schemas/tools/editor.sop) · [Base drawing calls](../../schemas/tools/drawing.sop)

## What the editor can do

All calls use SOP references. The editor loads the public catalog and the scene before lifting literals from the readings. A repeated literal retains all possible sources. Changing a node by reference keeps its identity after renaming. A newly created object is visible to the next call. Unknown references, duplicate fields, stale revisions, invalid argument types and overlapping nodes are rejected. A refusal leaves the parent session intact.

| Task | Calls after the tool.draw- prefix |
| --- | --- |
| Create and change objects | node, shape, rename, set, scale, dimensions, copy |
| Choose and organize | find, select, pair, include, group, ungroup |
| Place and align | move, at, place, swap, layout |
| Connect | arrow, redirect, reverse, reconnect. Use set for line style and label |
| Delete | remove refuses referenced objects. delete also removes incident edges and repairs groups |
| History | undo, redo, clear, reset to starting board |
| Questions | inspect, count, inventory, explain, ask, ask-link, cancel |
| Catalog | help, examples |
| Bar charts | bar with two supplied literals, clear-chart |
| Transaction | render, export, check, followed by tool.halt |

The remaining calls are tool.dialog-name, tool.dialog-recall and tool.dialog-reply. Name memory distinguishes user, assistant and other named roles. The speech tool selects from 197 archived rVSS readings in 42 groups. It supplies the assistant turn in syntax. Editor notifications and name confirmations are operational text. Help and examples are read-only. No model generates the notification text.

## Boundaries

This Python implementation supports a diagram editor, positive or zero bar values and a finite dialogue inventory. Its SVG checks cover identities, visible labels, node separation, basic contrast, edge membership and chart values. They do not guarantee optimal connector routing, perfect group geometry, absence of edge crossings or human satisfaction. WebMeet includes requests for avatars, illustrations, multi-page documents and advanced charts outside this scope.

## Reproduction

From the repository root, set the data directory as in the diagram pilot. The build uses the previous processed archives, the pinned WebMeet checkout, original CLINC training data, the existing local dialogue extractions and rVSS. No fitting occurs in these commands. Prebuilt compressed records allow training without those extraction caches.

```sh
source experiments/diagram_dialogue/env.sh
python -m unittest discover -s tests -p 'test_editor.py'
python experiments/editor/clients.py
python experiments/editor/build.py
python experiments/editor/dialogues.py
python experiments/editor/speech.py
python experiments/editor/web.py
python experiments/editor/mixed.py
python experiments/editor/freeze.py
```

The circuit checker receives the public constants once and a new fork for every input, state and causal trace. During the replay, the VM rebuilds each transaction and compares all observed wires, responses, state hashes and rendered SVG hashes. The archived task families also compare against independent expected scenes. Simulated edit examples, matched WebMeet requests and inferred speech families have weaker semantic supervision. A successful replay establishes executability only.

The tooling uses WireVM's registered stateful calls. The numeric teaching command for a pure arithmetic TWire does not implement stateful edits, user turns or SVG validation. The normal language-inventory checks and original tests remain active.

## FunctionGemma

Use the original BF16 [Google checkpoint](https://huggingface.co/google/functiongemma-270m-it) or the verified [Unsloth distribution](https://huggingface.co/unsloth/functiongemma-270m-it/tree/79eaaa84125b897f5a0ad6638362b864fec813ad). Both weights and the original SentencePiece model are checked against the Google hashes. The alternative fast-tokenizer configuration is unused. Set FUNCTIONGEMMA_ROOT to the directory containing model.safetensors and tokenizer.model. Adapt the 100,326,016 Transformer parameters and freeze only the tied input and output embedding. Use the unmodified vocabulary and compute loss on the complete serialized calls plus the end-of-turn marker.

```sh
source experiments/diagram_dialogue/env.sh
python experiments/editor/gemma_data.py
python experiments/editor/gemma_fit.py 2
```

## Wire policies and execution

Both models use the same reader circuits and the same typed references. Each wire has a 1,024-component bipolar role–value bundle plus 80 learned features from hashed role–value pairs. toolVSS scores the next call using a sum of projected wires and the current decision marker. wireVSS uses five causal Transformer layers of width 192. Both select the tool and its live argument references. They execute one call and read its result before deciding whether to continue. The first call sees no results. FunctionGemma emits a complete SOP program from text and the public board. It has to anticipate any new handles. The executor checks every reference in order. The reader supplies literal provenance to the executor for all three.

Training supplies the demonstrated prefix. Execution supplies only the model's own previous actions and actual observations. The development loss selects one epoch per model. A refusal rolls back the turn and counts as a failure even when an unchanged diagram would match the reference.

```sh
source experiments/diagram_dialogue/env.sh
python experiments/editor/wire_data.py
python experiments/editor/bind.py
for mode in toolVSS wireVSS
do
    python experiments/editor/wire_fit.py "$mode" 6
    python experiments/editor/compare.py "$mode" dev
done
MEASURE_INT8=1 python experiments/editor/distribute.py catalog toolVSS wireVSS
for mode in toolVSS wireVSS toolLLM
do
    python experiments/editor/compare.py "$mode" test
done
```

Reports live at `$DR/common/<mode>-<split>-report.json`. The test includes the separately frozen 128-task dialogue panel. The raw outputs stay in external storage.

## Browser parity

Run the following from the repository root after both wire models have finished and the nlu-demo reader is available.

```sh
source experiments/diagram_dialogue/env.sh
python experiments/editor/release.py
python experiments/editor/parity.py
node experiments/editor/parity.mjs
```

The first 200-turn check used 182 sessions and exercised all 43 selectable operations. All 200 reference programs produced the same state and tool responses. Python and JS agreed on execution, committed programs and effects for both compressed models. Five toolVSS and three wireVSS requests were refused in both implementations. The check compares refusals by status. A new example is added from training if development lacks a tool. This is an implementation test. It does not estimate accuracy on new conversations.

## Coverage and uncertainty

[Operator counts](operator-coverage.csv) include multiple occurrences of the same tool within a request. The request columns count a given tool at most once per request. The host always handles rendering, checking and halting. The 247,087 training requests contain 329,878 learned calls. The 7,831 development and 8,137 test requests contain 10,650 and 10,924 calls. Clear-chart and export each have one demonstration. Find and redo occur in training only. The separate wording panel also exercises search and clarifications.

Run coverage.py to recompute the counts. Run report.py after all three test runs. Its 10,000 paired bootstrap samples draw whole sessions with replacement, so the same resampled cases contribute to every policy. The reported range is conditional on these fitted models and this set of tasks. A boundary estimate such as 22/22 produces a degenerate empirical interval. It gives no guarantee on a fresh population. The blind sheet uses a hash sample of 30 SODA requests with order randomized per row, without filtering on agreement or correctness. Only the separate external key reveals the order.

## Browser editor

Direct turns mouse and inspector values into sourced input wires. Translated sends an English description through the selected model. Its direct comparison executes on an isolated snapshot and cannot supply arguments to the prediction. Save chat keeps both effects. The legend is a live view outside the exported SVG. The seven layouts share one call. The training set covers row and column. The other presets are available directly and can fail in translation.

The [edge audit](edge-coverage.csv) counts label and style calls on existing arrows. In the training data none of these calls had multiple arrows available. Run python experiments/editor/edge_coverage.py to reproduce it. This is a coverage limitation even when the SVG is valid.

## Geometry and reproduction

The 23 outlines come from [the editor catalog](../../worlds/editor/catalog.sop). The two additional mouse gestures for nodes use the existing draw-at and draw-dimensions contracts. The two calls commit as one gesture. For an edge, draw-set accepts a tail angle, tip angle or route. Angles run clockwise from the positive X axis and stay relative to the node centre. A route lists user-supplied bends in board coordinates. Auto clears the corresponding constraint. Reversing an edge reverses the bends and swaps its attachment angles. Automatic routing searches around node bounds. It can still encounter crowded areas, edge crossings or label collisions.

The new renderer changes SVG bytes. Replaying [editor-v1](traces.py) uses the version 1 path and label algorithm so both the original trace and SVG digests remain mandatory. The current editor uses version 2. The model comparison used the same frozen execution behaviour for all three strategies before adding interactive routing. The new shapes, attachment controls and bend gestures were outside the fitted examples.
