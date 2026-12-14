# E19 · One VSA point per complete assistant reply

We tested whole replies from SODA, including multiple sentences and local references, through the field decoder.<br>
Of 354 replies, 262 used only the 24,576 available literals. With exact source points in FP16 the decoder recovered 255 replies at D = 8,192 and 262 at D = 16,384.<br>
Start the full prediction run at 8,192 and evaluate generated replies separately from this recovery test.

## Unit of prediction

[ReplyFields](../../wirevm/reply.py) builds one vector from every sentence of one
speaker turn. Each sentence gets a separate reference namespace. A signed offset is
relative to its source wire inside that namespace. The position bound to a wire
counts from the beginning of the entire turn. Each wire contains its type, arity,
ordered slots, slot domains and values, including reference offsets, plus one hop
of linked information. The ordered slot index distinguishes repeated keys.
Independent bipolar atoms are deterministic functions of their labels.
BIND is elementwise multiplication. BUNDLE adds and normalizes to length √D.

The header adds two atoms, for the total number of wires and number of sentences.
For every internal sentence boundary it adds a boundary ordinal bound to the end
offset. The final point is the normalized sum of the header and the position-bound
wire vectors. A reply with five sentences therefore occupies one position in the
causal model. No intermediate predictions are fed back between sentences.

The decoder infers the two counts, then the strictly increasing boundary offsets,
then the wire fields within each span. A second pass subtracts the other estimated
contributions and accepts a revision only when its whole-reply cosine improves.
The only lookup over language values is a literal inventory, optionally extended
by values already supplied by the user. There is no catalog of replies, sentences
or wires. The decoder accepts up to 128 total wires, 24 sentences, 48 wires per
sentence and 32 slots per wire. Those are inference limits. Training encodes all
complete turns, including longer documents.

## Recovery before learning

[Sampling](turns.py) uses distinct complete assistant turns from the SODA pilot test
split. We stratify by total wires and number of sentences, sampling up to 48 per
stratum for each of two disjoint sets. The [pool counts](replies.json) and the
digest per run make the comparison auditable. The samples overrepresent long replies.
The recovery test supplies neither expected shape nor user-specific literals.
The denominators for field counts include only turns with available literals.

| D | Exact / 354 | Multi-sentence exact / 240 | Repeated groups / 570 | Backward / 2,125 | Forward / 1,604 |
|---:|---:|---:|---:|---:|---:|
| [2,048](turns-0-2048.json) | 167 | 76 | 251 | 1,303 | 992 |
| [4,096](turns-0-4096.json) | 212 | 112 | 415 | 1,854 | 1,380 |
| [8,192](turns-0-8192.json) | 255 | 155 | 542 | 2,113 | 1,591 |
| [16,384](turns-0-16384.json) | 262 | 162 | 570 | 2,125 | 1,604 |
| [32,768](turns-0-32768.json) | 262 | 162 | 570 | 2,125 | 1,604 |

At D = 8,192 all seven errors with available literals came from the 41–128 wire
stratum. All 354 segmentations were recovered at each of the dimensions above.
On a disjoint set using the same signed int8 quantization as the training cache,
[D = 8,192](turns-1-8192.json) recovered 259 of 267 representable responses and
[D = 16,384](turns-1-16384.json) recovered all 267. The eight errors were again in
turns longer than 40 wires. Including missing literals, the results are 259 and 267
out of 354. The change of sample prevents attributing differences between sets to
quantization. The earlier [single-sentence control](recovery.py) measures a different unit
and does not enter the training path.

## Training and evaluation

[CircuitVSS](../../wirevm/circuit.py) projects each full turn vector to width
512. It adds learned position and speaker embeddings, applies six causal
Transformer blocks and projects to one normalized point of dimension 8,192.
The direct objective minimizes one minus cosine similarity to the next complete
assistant turn. The input at each target position ends immediately before that
turn. There is no text, action, retrieval or field supervision in this objective.

The [cache](cache.py) deduplicates turns per source while retaining all occurrences
and the original conversation order. Its signed int8 storage uses scale 1/24.
The [exposure audit](verify.py) checks items, total and target circuits, and total
and target wires against wireVSS. The adaptation passes use the selected pairs and
original practice examples without artificial prefix extension or question removal.
The complete source counts match. E11/E16 treated all non-user turns as targets.
SmolTalk has 291 system messages with 570 circuits and 4,324 wires. The audit
independently counts them in the CSVs. E19 and BPE keep those messages in context
only. E19 uses a distinct system role. The optimizer, number of updates, model
sizes and practice augmentation differ. The experiment is a test of direct VSA prediction.

The [evaluation](evaluate.py) runs from quantized predictor ZIPs. It compares
the real next response with a later response in the same conversation, and reports
similarity after shuffling context. Free dialogue uses rVSS readings, the model's own
previous decoded replies and the existing decodeNL. A failed decode is recorded as
an empty answer. All nonempty results are checked with soplang-nlu. None of these
structural measures awards credit for conversational plausibility.

Run from the repository root with the [Spark environment](../../spark/README.md).
The volume check requires the completed E16 transfer run. All large files live
under `WIREVM_DATA`, by default `../external-data/wirevm`.

```sh
L=experiments/e19_circuits
bash "$L/sweep.sh"
for d in 8192 4096; do python "$L/recovery.py" "$d" 1; done
bash "$L/turns.sh"
for d in 8192 16384; do python "$L/turns.py" "$d" 1; done
CUDA_VISIBLE_DEVICES="" python "$L/cache.py" 8192 7
bash "$L/run.sh"
bash "$L/wide.sh"
```

The [wide run](wide.sh) holds the optimizer schedule and Transformer width constant
and doubles the sizes of the input and output projections. Parameter counts change.
[Staged preparation](stage.py) buffers four groups of sources and verifies ordered
example IDs, raw source hashes, lengths and volumes against the primary run before
use. The 8,192-component cache stays available for reuse. The 16,384-component run
retains the small indices, digests and reusable practice vectors and releases each
temporary pretraining block after its optimizer checkpoint is written.
