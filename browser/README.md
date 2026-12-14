# Browser inference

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
