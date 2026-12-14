# E19 · One VSA point per complete assistant reply

We trained circuitVSS to predict one VSA point per complete response on 99,397,898 pretraining wires at two dimensions.<br>
Doubling the dimension recovered all 262 representable reference replies, but [masked direct generation](wave-4/comparison.json) scored 41/131 plausible turns versus 45 at D = 8,192.<br>
Keep E18 direct in the browser. The best whole-response cleanup result was 55/131.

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

## Effects of training on raw whole-turn points

The [full exposure report](exposure-8192.json) verifies 1,094,661 examples,
8,183,212 complete turns and 99,397,898 wires. Of 3,895,897 response targets,
82,427 exceed 40 wires, including 2,813 over the decoder's total wire limit.
The longest example in pretraining has 25 turns. The model can accept 127
prior turns plus its initial position. Long-range continuity beyond the training
examples is untested.

The [direct predictor](direct/train.json) has 27,380,224 parameters. The fourth
speaker embedding distinguishes system, user, assistant and the empty prefix.
Its data contain no model-specific action labels. Each prediction is a direction
of norm √D. The dot product divided by D is cosine for normalized points.

| Stage | SODA preferred / 256 | Practice preferred / 202 | Native validity on 131 free social turns |
|---|---:|---:|---:|
| [base-1-10](direct/base-1-10.json) | 170 | 115 | 43 |
| [base-1-22](direct/base-1-22.json) | 179 | 109 | 28 |
| [base-1-39](direct/base-1-39.json) | 182 | 121 | 69 |
| [mixed](direct/mixed.json) | 168 | 142 | 26 |
| [focused](direct/focused.json) | 171 | 198 | 62 |
| [practice-02](direct/practice-02.json) | 162 | 198 | 79 |
| [practice-04](direct/practice-04.json) | 164 | 201 | 70 |
| [practice-08](direct/practice-08.json) | 155 | 198 | 94 |
| [practice-12](direct/practice-12.json) | 157 | 199 | 105 |

The [direct diagnostic](evaluate.py) takes the actual prior turns and compares two
whole vectors from the same dialogue by cosine. These pairs differ from E16.
Free generation takes only user readings and the model's own reconstructed replies.
Native syntax validation can pass for an absurd sentence. For instance, an early
output contained the values “you”, “am” and “cube” before decodeNL rendered it.
The rising rate of valid syntax does not establish that the model has learned to chat.

The [matched isolation test](direct/isolate.json) takes one turn per dialogue.
For 202 held-out social exercises, both the real circuits and their exact VSA points
gave 202/202 normalized text matches through decodeNL. The first focused predictor
gave 40 exact circuits and 46 exact strings. An alternate valid answer can miss both
metrics. On 202 SODA examples the same decoder got 187 normalized text matches from
the original circuits and 146 via the oracle point and limited literal inventory.
This separates surface errors, unbinding failures and prediction errors.

An [ambiguity count](ambiguity.json) finds 983 exact quantized histories with
multiple next-turn targets among 139,539 distinct histories in focused practice.
They account for 21,315 of the 192,379 targets. A deterministic predictor can
match at most 180,386 of these targets exactly. This count alone cannot explain
all errors. The lookup is only for this offline audit.

```sh
L=experiments/e19_circuits
python "$L/ambiguity.py"
python "$L/repeat.py" direct 12
python "$L/evaluate.py" direct practice-02 practice-04 practice-08 practice-12
python "$L/isolate.py" direct focused practice-04
bash "$L/distance.sh"
bash "$L/denoise.sh"
```

## Whole-point denoising

[The denoiser](../../wirevm/point_denoise.py) has 9,449,472 parameters. It learns a
mapping from one noisy point to one clean point. It cannot access text, stored examples,
the context or the predictor's hidden layers. We train on the original VSA targets in
all 153 modules, then on mixed and focused practice. At inference it receives only the
predicted point. The standard unbinder and decodeNL follow. The predictor stays frozen.

[Gaussian training](clean-8192/train.json) adds isotropic noise to clean unit vectors.
The signal coefficient is sampled uniformly in [0,1] and the noise coefficient is the
square root of one minus the squared signal coefficient. The resulting vector is
renormalized. A separate trial uses a bundle of two actual response points with a
uniform relative distractor weight in [0,1) as the noisy input. Another trial applies
the same network four times with no branching or text scoring.

[Masked review 1](wave-1/comparison.json) used 488 distinct histories, including 20
exact matches from earlier reviews. One assistant reviewer had seen some examples
before grading. Natural and generic replies both count as plausible. Each variant
produces its own conversation history. This is a development panel.

| Focused passes | Denoising | Native validity / 131 | Natural | Generic | Plausible | Clean / 32 |
|---:|---|---:|---:|---:|---:|---:|
| 1 | none | 62 | 18 | 3 | 21 | 0 |
| 1 | Gaussian | 98 | 23 | 5 | 28 | 0 |
| 12 | none | 105 | 27 | 18 | 45 | 1 |
| 12 | Gaussian | 117 | 35 | 17 | 52 | 0 |

Extra practice increased direct plausibility by 18.32 percentage points (95% paired
session bootstrap +9.09 to +28.12). The denoiser added 5.34 points at pass 12
(−0.77 to +10.95). It has not established a reliable gain at this stage.
Both changes together left almost three in five turns odd. The browser stays on E18.

```sh
L=experiments/e19_circuits
python "$L/masked.py" prepare 1
python "$L/masked.py" report 1
python "$L/denoise.py" apply clean 4 direct practice-12
bash "$L/bundle.sh"
```

## Repeated point cleanup

At D = 8,192 we compared the Gaussian denoiser to one trained with interference from
a second real point. Both maps take only a VSA point. Training on a mixture uses the
stronger component as the target. We applied each learned map either once or four
times to the same predictor checkpoint after 12 practice passes.

| Variant | Valid / 131 | Natural | Generic | Plausible | Clean / 32 |
|---|---:|---:|---:|---:|---:|
| Unmodified prediction | 105 | 27 | 18 | 45 | 1 |
| Gaussian once | 117 | 35 | 17 | 52 | 0 |
| Gaussian four times | 125 | 32 | 23 | 55 | 1 |
| BUNDLE once | 115 | 24 | 21 | 45 | 0 |
| BUNDLE four times | 112 | 24 | 22 | 46 | 0 |

The [masked comparison](wave-2/comparison.json) found no clear improvement from repeating
Gaussian cleanup (+2.29 percentage points, 95% session bootstrap −4.64 to +8.80).
BUNDLE cleanup at four applications was worse than Gaussian at the same depth
(−6.87 points, −13.56 to −0.76). The large gap between 125 valid and 55 plausible
answers is why syntactic recovery alone is insufficient. Reproduce the report with
`python experiments/e19_circuits/masked.py report 2`.

## Dimension and objective

The full [16,384-component exposure audit](exposure-16384.json) matches the [8,192-component
audit](exposure-8192.json) exactly. Both predict a single vector for a complete assistant turn.
The larger input and output projections bring the model from 27,380,224 to 35,777,024
parameters. The INT8 predictor ZIPs after 12 practice passes are 25,061,963 and 32,355,485
bytes respectively. They exclude the syntax reader, VSA literal book and decodeNL.
A separate 8,192-component run minimizes unsquared Euclidean distance between unit vectors.
Cosine loss is half their squared distance. Both objectives use only VSA targets.

| D | Objective | Practice passes | Cleanup | Valid / 131 | Plausible / 131 | Clean / 32 |
|---:|---|---:|---|---:|---:|---:|
| 8,192 | cosine | 1 | none | 62 | 21 | 0 |
| 8,192 | distance | 1 | none | 60 | 21 | 0 |
| 16,384 | cosine | 1 | none | 53 | 19 | 0 |
| 8,192 | cosine | 12 | none | 105 | 45 | 1 |
| 8,192 | distance | 12 | none | 110 | 42 | 1 |
| 16,384 | cosine | 12 | none | 97 | 41 | 1 |
| 8,192 | distance | 12 | Gaussian ×4 | 126 | 51 | 2 |

[First comparison](wave-3/comparison.json) and [final comparison](wave-4/comparison.json)
use the same development prompts, with previous labels carried over for identical histories.
The difference between the wider and original models after 12 passes is −3.05 percentage
points (95% paired session bootstrap −11.54 to +4.76). Four cleanup passes improved the
distance model by 6.87 points (+3.17 to +10.77), with no clear gain over the original raw
model. Intervals are exploratory and unadjusted for multiple comparisons. Increasing vector
size helped when unbinding an exact encoded response, but showed no clear benefit when
predicting it from the conversation. All experimental ZIPs remain under external storage.

```sh
L=experiments/e19_circuits
bash "$L/distance.sh"
bash "$L/more.sh" distance
bash "$L/more.sh" wide
python "$L/masked.py" report 3
python "$L/masked.py" report 4
```
