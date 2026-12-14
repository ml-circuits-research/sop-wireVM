# E20 · What makes wireVSS repeat polite replies?

We audited E18 and tried continuing it on short follow-ups, shared topics and instruction data.<br>
After 32,040 examples, correct context assignments rose from 145 to 204 of 256 while plausible free responses fell from 96 to 30 of 131.<br>
Keep E18 deployed and measure context recognition and free generation separately.

## Where the narrow range comes from

[Audit](audit.json) counts complete, lowercased responses after normalizing punctuation.
The four social sources of the short E18 practice pass contain **146,565 turns but 131 distinct
responses**. The ten most frequent account for 50,781 turns. Recall and value exercises supply
45,814 additional turns with different goals. The [pre-shortening count](../e18_topics/training.json)
was 102 distinct social responses. Optional final questions account for the increase.

The [earlier selection](../e16_transfer/mine.py) of 116,159 SODA pairs has 87,839 distinct answers
but favors certain openings, excludes inputs under four words and discards earlier turns. This
selection runs in the mixed stage only. At checkpoint 22 the [mixed model](mixed) already
matches a short-practice formula in 122/131 free social turns. E18 direct matches 126/131,
searchVSS 119/131. A match measures concentration. Several phrases are perfectly appropriate in
context and occur in multiple sources. These are generated responses, with no lookup during inference.

[SODA diversity](diversity.json) covers all fully read dialogues in the training split. Count
the second speaker as the target, as in wireVSS pretraining. The released checkpoint uses
the first 22 stages, before the complete 39-stage run. For a user turn consisting only of
“why” we report how often the next response contains the word “because”. This lexical
diagnostic does not judge whether the explanation makes sense.

| Stage | Responses | Distinct | Match final formulas | Why | Distinct answers to why | Contain because |
|---|---:|---:|---:|---:|---:|---:|
| 22 | 2,188,601 | 1,767,569 | 4,486 | 449 | 433 | 243 |
| 39 | 3,852,864 | 3,044,129 | 7,777 | 828 | 785 | 444 |

## Controlled continuation

Use E18 checkpoint 22 as the common starting point. Keep the 12.9M architecture, VSA codec,
vocabulary, decoder and alignment objective. Use only existing training splits with complete
readings and blacklist the development and reserved prompts when selecting the new examples.
The procedure does not use ratings, user logs, extra semantic models or a hand-written phrase list.
The [initial pretraining](../e16_transfer/README.md) already used instruction sources.
This intervention changes their presence in the final training distribution.

* [Prepare](prepare_mix.py) samples each of the 145 formalized SODA modules. Take up to 512
  short follow-ups (at most four words, with the previous exchange) and 512 other exchanges
  sharing a word below 1,500 occurrences in the frozen vocabulary, including unknown words.
  Keep at most one example per dialogue and normalized answer within each module.
  The threshold is a sampling choice. It sometimes admits ordinary words or names.
* The [manifest](sources.json) records source digests, selected ID digests, VSA cache hashes
  and counts. The SODA pool has 147,752 examples, 124,932 with an earlier exchange,
  4,737,330 wire occurrences and 1,328,617 supervised response wires. Supervise only the
  final answer. Context is at most 88 positions and the response fits the 72 remaining positions.
* [Train](train.py) uses a common prefix of 126,248 examples and forks before quantization.
  Both arms reset the optimizer, use 21,504 final examples and 672 updates. The instruction
  arm substitutes 2,948 advice, 1,609 question, 1,753 Everyday and 92 SmolTalk examples.
  These are varied instructions and answers, including factual material. This is not a
  controlled injection of verified facts. The number of supervised wires varies with answer length.
* [Context test](context_test.py) scores two assignments of two real responses on test splits.
  For follow-ups we swap the preceding exchange while preserving each short question and
  answer together. For instruction pairs we swap the prompts. Literal labels must be identical
  in both assignments and copying is disabled only for this test. We sum negative log
  likelihoods and count assignments that favor the real pairing. Chance is approximately 50%.
* [Free generation](eval.sh) uses the archived E17 development harness, rVSS and the same
  131 social turns across 36 sessions. The [masked review](review.py) reuses ratings only for
  identical full histories. The reviewer is the coding assistant. No independent human test
  is implied. The previous 80-turn holdout is not scored again. The [word diagnostic](measure.py)
  counts input literals appearing in at most three development prompts and reused in the
  output circuit. Literal overlap does not establish semantic relevance.

## First two checkpoints

| Model | Examples added | Context pairs / 256 | Instruction pairs / 180 | Plausible / 131 | Clean / 32 | Situation or detail / 77 |
|---|---:|---:|---:|---:|---:|---:|
| E18 direct | 0 | 145 | 108 | 96 | 12 | 37 |
| SODA 4 modules | 3,368 | 183 | 106 | 50 | 1 | 19 |
| SODA 32 modules | 32,040 | 204 | 114 | 30 | 0 | 9 |

See [assignment scores](context.json), [early masked review](wave-1/comparison.json) and
[topic review](wave-1/topic.json). The early loss of plausible turns is already large at
four modules (−35.11 percentage points, 95% paired session bootstrap −44.52 to −25.58).

## Reproduction

Run in the repository root with the E16, E17 and E18 assets and the sibling formalized dataset.
The model archives, selected vectors and anonymous ordering stay in external storage.

```sh
N=experiments/e20_generalize
D=${WIREVM_DATA:-../external-data/wirevm}
mkdir -p "$N/mixed"
for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:experiments/e16_transfer; do
  node experiments/e16_transfer/panel.mjs "$D/models/e16/wave-22/mixed/browser.zip" rvss "${entry#*:}" greedy "$N/mixed/${entry%%:*}-greedy.json"
done
CUDA_VISIBLE_DEVICES='' python "$N/audit.py"
CUDA_VISIBLE_DEVICES='' python "$N/diversity.py"
CUDA_VISIBLE_DEVICES='' python "$N/prepare_mix.py"
python "$N/train.py"
python "$N/rehearse.py"
bash "$N/eval.sh" soda-4 soda-32 soda-124 dialogue instruction qa rehearsal interleaved
python "$N/context_test.py" brief soda-4 soda-32 soda-124 dialogue instruction qa rehearsal interleaved
CUDA_VISIBLE_DEVICES='' python "$N/measure.py" brief soda-4 soda-32 soda-124 dialogue instruction qa rehearsal interleaved
for wave in 1 2 3; do
  python "$N/review.py" prepare "$wave"
  python "$N/review.py" report "$wave"
  python "$N/review.py" topic-report "$wave"
done
```

## Matched continuation

| Model | Added examples | Response wires added | Context / 256 | Instruction / 180 | Plausible / 131 | Situation or detail / 77 |
|---|---:|---:|---:|---:|---:|---:|
| Common prefix | 126,248 | 1,135,413 | 210 | 111 | 25 | 11 |
| Conversation only | 147,752 | 1,328,617 | 211 | 110 | 26 | 7 |
| With instruction | 147,752 | 1,448,632 | 214 | 130 | 21 | 6 |

The [masked comparison](wave-2/comparison.json) shows 14 improvements and 19 regressions with
instruction (−3.82 percentage points, 95% paired bootstrap −14.40 to +6.82). Neither arm
produced a clean session. Both matched the short practice set just once. In the instruction
arm rare literal reuse rose from 2 to 9 cases, but none of the 77 [topic turns](wave-2/topic.json)
earned credit for an appropriate specific detail. One non-social instruction-panel turn
hit a repetition stop. An example of the difference between lexical overlap and relevance is
the answer “Why do you want to be a bicycle?” to a commuter who needs their bicycle for work.
Recognizing a response under a given context does not establish the ability to generate it.

## Did the common SODA prefix hide the effect of instruction?

[Restart from E18](rehearse.py) for each arm. Use 201 instruction batches (6,402 examples)
or 201 existing practice batches (4,020 examples), or alternate the same batches for 402
updates. These exposure budgets differ. Interleaving tests protection against forgetting,
with the same practice exposure as the practice-only arm and additional updates.

| Arm | Response wires added | Context / 256 | Instruction / 180 | Plausible / 131 | Clean / 32 | Situation or detail / 77 |
|---|---:|---:|---:|---:|---:|---:|
| E18 | 0 | 145 | 108 | 96 | 12 | 37 |
| Instruction only | 177,717 | 180 | 132 | 21 | 0 | 11 |
| Practice only | 43,368 | 139 | 105 | 92 | 9 | 35 |
| Interleaved | 221,085 | 156 | 127 | 75 | 4 | 23 |

[Interleaving](wave-3/comparison.json) restored many plausible replies compared with
instruction alone. It still trailed the rehearsal control by 12.98 percentage points
(95% paired bootstrap −20.77 to −5.47). The [instruction-only outputs](qa/short-greedy.json)
reuse an uncommon literal 26 times in 131 social turns. None of the 77 [topical answers](wave-3/topic.json)
used a specific detail appropriately. For instance, the message about heading to the mountains
received “The mountains is a great way to find a new car. What do you have in mind?”
The repetition guard stopped three instruction-only generations and one interleaved generation
across all 178 turns per run. Missing social replies count as odd. These tests measure
conversational transfer and pairing. They do not constitute a factual knowledge benchmark.

## Short question sanity check

`CUDA_VISIBLE_DEVICES='' python experiments/e20_generalize/probe.py` replays the [six test
items](probe.json) from the advice and question sources with one exchange, complete readings,
a question ending in a question mark, at most 15 input words and at most 12 answer words.
Each starts a new session with the supplied spaCy-direct circuits. No reference answer enters
the model. The instruction variants answer the programming readiness prompt more naturally
in two cases. None answers the printing press question, and the three instruction variants
hit the repetition guard on it. This small diagnostic cannot estimate general factual accuracy.

## Can selection alone escape this response distribution?

`CUDA_VISIBLE_DEVICES='' python experiments/e20_generalize/candidates.py` measures all
[511 candidates](candidates.json) retained by E18 searchVSS on the 131 development
turns under its own histories. Of these, 480 match the 131 common social formulas after
normalization. **On 105 turns every available candidate matches one of them.**
There are four turns with no such candidate and 22 with a mix. A different selector could
change future histories. This is a diagnostic for the recorded pools only. A common reply
can still be appropriate, and a novel one can be nonsensical.
