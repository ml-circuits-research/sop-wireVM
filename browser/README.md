# Browser inference

We tested local inference with the quantized wireVSS model on a [300-message session](../experiments/e17_review/history.json).<br>
All messages produced an answer. The median retained history was four preceding exchanges.<br>
Use bounded history and rerun parity checks when changing the portable models.

The small talk trial uses [the E12 checkpoint](../models/chat-social-17316.zip). The demo carries
a separate, pickle-free portable ZIP. Both include the same quantized predictor and decodeNL.
Keep raw checkpoints and optimizer state outside Git.

Run from the repository root with the [Spark environment](../spark/README.md). The bundled
WebAssembly was built from kernels.c with Zig 0.14.1. Set ZIG to the compiler executable when
recompiling. The JavaScript reader adapter uses the syntax parser exported by soplang-nlu.

```sh
browser/compile.sh
D=../external-data/wirevm
python3 browser/export.py models/chat-social-17316.zip "$D/models/social-browser.zip"
node browser/check.mjs "$D/models/social-browser.zip" experiments/e12_social/volume-17316/social.json
node ../nlu-demo/scripts/build.mjs "$D/models/social-browser.zip"
```

The browser reconstructs NumPy's seed sequence and bipolar codebook from compact seeds. A
causal key/value cache preserves transformer activations. A GRU proposes factors using only
schema-compatible choices, then an independent unbinder scores the composed point. Literal
search is exhaustive over atoms, with a packed eight-bit dot product table. It includes user
values from the current context. The engine never selects a stored wire or answer.
The browser reserves 72 of 160 positions for the next answer and trims older context at the
start of a turn. Python slides its window during generation. Long sessions can therefore differ.
Floating point differences can also change close decisions. The parity report uses identical
input circuits and resets at each of 15 two-turn sessions. Reader differences are tested separately.

The default JS policy keeps a suffix of whole exchanges. A duplicate sentence, ignoring case
and punctuation, or three consecutive copies of a multiword phrase stop the reply before that
circuit. Uncommitted rows and transformer state are discarded. Inspect historyTurns for the
number of prior exchanges in this prediction. The repeated flag reports a sentence of at least
three words shared with the previous reply to a different input. A user may intentionally ask for
the same value again. The flag is diagnostic only. A legitimate rhetorical repetition can be cut
short by the within-reply check.

Pass `{guard:false}` as the fourth argument to createChat to reproduce the historical E12
decoding and truncation policy. The parity check uses this option. The default-policy integration
test is `node experiments/e13_dialogue/history.mjs "$D/models/social-browser.zip"`.
