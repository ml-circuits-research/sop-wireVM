# Browser inference

We ported the shared SOP editor, its tool contracts and both compact wire policies to JavaScript.<br>
All 200 implementation checks matched Python, including the refusals of each compressed model.<br>
Use the [live demo](https://ml-circuits-research.github.io/nlu-demo/) and inspect the proposed SOP calls, observations and board changes.

[Editor](editor.mjs) · [Transaction](editor-vm.mjs) · [Geometry](editor-scene.mjs) · [SVG](editor-svg.mjs) · [Wire features](editor-wires.mjs) · [Policy inference](editor-network.mjs) · [Models](../models/editor/release.json) · [Reproduction](../experiments/editor/README.md#browser-parity)

The shared catalog includes the public handles, parameter domains, reply forms, directions and palette. Only the selected policy and reader load. The worker keeps the proposed program separate from its actual effects. Direct Help and Examples buttons invoke their read-only tools, while typed requests go to the model. The interface describes committed changes using object properties. The raw tool response is retained for history and parity checks.

For labels outside the ASCII metrics table, the JS renderer estimates width. The verification compares state, accepted calls and tool responses. It does not require byte-identical SVG files. The browser smoke test exercises SVG download, rollback, multiple calls, help, undo and redo.

## Previous drawing pilot

### Joint model

[Training receipt](../experiments/diagram_dialogue/drawing-chat.json) · [Policy](drawing-model.mjs) · [Actions](drawing.mjs) · [SVG](drawing-svg.mjs)

The speech bank is read through soplang-nlu and verified when opening the ZIP. Only the selected reader and policy load at runtime. Text choices and edits share a listwise objective over applicable calls. The context matrix uses int8 values and one floating-point scale per action, with separate float32 values for argument weights and the VSA projection. The variable number of admissible calls is handled by indexing state and action scores before normalization.

To rebuild in the diagram experiment environment, keep sop-llm-dataset, soplang-nlu and nlu-demo as sibling checkouts. The restore and discovery commands are needed only when the training paths are absent. Rebuilding replaces the mixed policy and its receipt. CUDA reductions can vary in the last digits. The shipped ZIP has a fixed digest.

```bash
source experiments/diagram_dialogue/env.sh
python "$DD/archive.py" restore
python "$DD/wording_archive.py" restore
python "$DD/wording_fit.py" original
python "$DD/wording_fit.py" varied
python "$DD/mixed_fit.py" prepare
python "$DD/mixed_fit.py" train
cd ../nlu-demo
node scripts/build.mjs
node tests/drawing-browser.mjs 'https://ml-circuits-research.github.io/nlu-demo/?mode=toolVSS'
```

The browser test uses playwright-core and Chromium. To check the local build, serve the docs directory and replace the URL with its localhost address. The optional earlier drawing-only comparison uses `python browser/drawing-fixtures.py` from sop-wireVM and `node tests/drawing-parity.mjs` from nlu-demo with the earlier checkpoint. The 459 identical decisions on 128 archived input sequences refer only to that port.

The vendored MIT module [drawing-hashes.mjs](drawing-hashes.mjs) bundles blake2b from @noble/hashes/blake2.js, shake256 from @noble/hashes/sha3.js and sha256 from @noble/hashes/sha2.js at 1.8.0 using esbuild 0.25.12 with `--bundle --format=esm --platform=browser --minify`. See [license](drawing-hashes.LICENSE).

## Earlier text generators

We compared portable and Python inference on identical rVSS inputs using three intermediate predictors.<br>
All 45 decoded outputs matched in text and SOP on this small portability check.<br>
Run parity again for the E29 release and judge the dialogue separately.

[Export](export.py) writes one compressed pickle-free ZIP per predictor. It includes
decodeNL, schema metadata and the seeds needed for each codebook. The JavaScript
worker reconstructs packed bipolar signs from NumPy seeds and scores the full set of
literal atoms with eight-bit dot product tables. It can add words from user input.
The selected model runs without a chat server. Checkpoint filenames, digests, the
number of passes and the data receipt are in the release manifest.

Use the [Spark environment](../spark/README.md) and run from the repository root.
The included WebAssembly uses Zig 0.14.1. To recompile, set ZIG to the compiler
executable and run browser/compile.sh. Use one common completed pass (1, 4 or 8).
The release script reads the external archives and verifies the training receipt.

```sh
export PYTHONPATH=. CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python browser/release.py 8 models/e29
python browser/parity.py models/e29
node ../nlu-demo/scripts/build.mjs
```

The parity check compares single prompts and a short dialogue. It uses the
original Python scoring path and disables the browser repetition guard. Empty
decodes count separately. Small numerical differences can change close decisions.
The earlier trial used E28 wave 22 for the two wire predictors and E19 direct
focused for the complete reply. [Its receipt](intermediate-parity.json) records
ZIP hashes. The temporary E19 test archive included its original E16 vocabulary.

wireVSS uses a GRU to propose factors and then an independent unbinder. pointVSA
emits a 2,048-component wire directly and shares the unbinder. The browser reserves
72 of 160 positions for generation, keeping a suffix of whole exchanges at the start
of a turn. The default guard stops before a duplicate sentence or three consecutive
copies of a multiword phrase. Uncommitted rows and transformer state are discarded.
Inspect historyTurns for the number of prior exchanges used. A legitimate rhetorical
repetition may be cut short. The repeated flag is diagnostic only.

circuitVSS predicts an 8,192-component reply point from up to 127 previous turn
points including the new prompt. [Reply decoding](reply.mjs) infers boundaries,
unbinds wires within each sentence, and accepts a refinement only if it improves
whole-reply cosine. The browser keeps 63 complete exchanges and limits each input
to 128 wires in 24 sentences. It has no hardcoded response or fallback model.

At [E29 pass 1](first-pass-parity.json) all 45 outputs matched after preserving
the space before a second sentence when the first had no text. Four pointVSA
replies were empty on both implementations. These are failures to generate.
The browser trial also ran a spelling correction, switched reader and architecture,
started a new session and downloaded the plain-text transcript. The final demo
uses a separate release receipt.
