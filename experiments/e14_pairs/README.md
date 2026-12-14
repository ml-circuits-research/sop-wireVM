# E14 · Paired conversations and transfer

We tested transfer from paired examples and traced the recurring encouragement about practice.<br>
That answer appeared 1,140 times per training pass. The new variants showed no clear overall gain.<br>
Keep the public baseline and test transfer from broader pretraining.

## What went wrong in the public model

[Trace](trace-public.json) checks the digest of the E12 browser archive and replays a recorded
rVSS example using the matching Python distribution. The encouragement about practice is an
[authored training target](../../spark/social-data.py), with 1,140 occurrences in 25,201
assistant turns per epoch in the final specialization, rank seven of only 25 distinct replies.
There were 427 distinct preceding prompts for that reply. The most common reply occurred 2,170
times. All 48 user turns containing the substring "news" in this training module had the same
celebratory target. The counts exclude earlier pretraining.

At inference the [predictor](../../wirevm/converse.py) chooses the next legal action. It may
close a wire after supplying required slots. It may end a nonempty circuit once all forward
references are resolved. It may end the reply between sentences after at least one is complete.
The trace records three wires, sentence, seven wires, sentence, turn. The positive margins are
score differences over the best eligible wire type. Neither a fixed sentence count nor an
emergency cap triggered the final turn in this example. The browser also has independent caps
and a guard against repetitions. The response is already present in the predicted circuits.

## Paired training

The [60-turn panel](cases.csv) was fixed before the new exercises. It covers ten sessions of six
exchanges each, with topic changes, literal recall and ordinary small talk. The two synthetic
dialogue arms share history in the social module. In the recall module they vary either the
requested value in history or the final question. We keep an adjacent pair only if the original
content-based split agrees for its two dialogues. This leaves about 1.2% of pairs for testing.
[Pair checks](pairs.json) cover prompt overlap with E13 and E14 after simple normalization.
The test split shares wording and template families with training. Earlier data can overlap.

[Training](pairs.py) starts from the same quantized E13 aligned-4000 predictor and uses three
epochs, learning rate 0.0001, batch size 20 and the E13 alignment loss. A batch keeps both arms
together. The nested 25% and 100% subsets contain 3,235 and 12,943 pairs respectively. Both
include an additional 2,500 older value and 2,500 social dialogues. Per pass this gives
228,855 or 672,856 wires, including 119,415 or 363,226 supervised answer wires. The
[context variant](context.py) prepends a complete, unrelated training conversation, without
loss on the prefix, to 2,367 or 9,435 pairs. The additional 152,372 or 613,168 context positions
include markers and are recorded separately. Copy source positions shift with the prefix.

| Model | Natural / 42 | Exact / 10 | Reused / 60 | Short natural / 48 | Short exact / 16 | Recall / 100 |
|---|---:|---:|---:|---:|---:|---:|
| E13 aligned-4000 | 10 | 0 | 4 | 12 | 10 | 24 |
| Pairs 25% | 14 | 7 | 6 | 13 | 13 | 89 |
| Pairs 100% | 13 | 8 | 5 | 12 | 14 | 97 |
| Context 25% | 19 | 7 | 3 | 8 | 13 | 89 |
| Context 100% | 18 | 6 | 1 | 12 | 14 | 95 |

The [review](results.json) gives credit for plausible alternatives, with subjective unblinded
ratings from a single reviewer. The main rVSS test uses the guard and counts complete normalized
answers reused anywhere earlier in a session. Eight acknowledgments are reported separately.
The short E13 test disables the guard for comparability with the earlier run. The final column
uses held-out paired-recall exercises, spacy-direct readings, free history and strict final values.
The large transfer gains on familiar wording do not extend consistently to new conversations.

## Sensitivity to wording

[Probe](nuance.mjs) crosses twelve openings with good/bad and presence/absence of "some".
A fresh session for each of 48 prompts isolates the current utterance. On this set both public
readers produced identical inputs and outputs. [Checks](nuance.py) verify that the readings
keep the critical words and compare points reconstructed using the E12 Python codec. Even when
the points differ the predictor can return identical circuits. Seven out of 24 opposite pairs
had identical output circuits, with zero proposal drift. Ten of the 24 negative inputs produced
an invitation to celebrate. Only two pairs got an explicitly appropriate reaction on both sides.

[Polarity practice](../../spark/dialogue-polarity.py) adds adjective contrasts in other contexts
to the context-25 design. It excludes "news" from the new prompts. The older training material
already contains this noun. The two runs add 986 and 3,944 pairs respectively, with unchanged
epochs, a larger number of updates and a changed pool of context donors. This is a targeted
development test, designed after the issue arose. We counted clear positive or sympathetic
reactions using a manually reviewed [table](tone.csv) of generated texts. Neutral requests to
elaborate can be plausible but do not demonstrate sensitivity to polarity. This scoring table
has no role in training or inference.

| Model | Good / 24 | Bad / 24 | Both / 24 | Invites celebration on bad / 24 | Long natural / 42 | Short natural / 48 |
|---|---:|---:|---:|---:|---:|---:|
| Public E12 | 13 | 4 | 2 | 10 | — | — |
| Context 25% | 7 | 1 | 0 | 7 | 19 | 8 |
| Add 986 pairs | 18 | 11 | 10 | 2 | 20 | 9 |
| Add 3,944 pairs | 19 | 21 | 18 | 0 | 20 | 12 |

[Full results](nuance.json) show strong but narrow transfer on this probe. The larger
[run](polarity-100/nuance.json) responds appropriately to both adjectives after "I have some",
yet after "I have" it says goodbye for good news and promises to remember bad news.
In the longer panel it reacts to a customer's purchase as a disappointment. Both polarity
runs reuse three whole answers in 60 turns. Exact recall is 8/10 and 7/10 on the long panel,
12/16 and 13/16 on the short panel. There is no clear overall gain to justify a release.

## Reproduce

Use the [Spark environment](../../spark/README.md), the saved syntax CSVs, the E11 control and
E13 aligned-4000 checkpoints and a sibling nlu-demo build. To recreate practice data, run the
three generators under spark with `WIREVM_DATA` pointing to external storage, then run
`python -m wirevm.textdata build --name NAME --dialogues "$D/NAME.jsonl" --licence original --jobs 8`
for each module with spacy-direct. Experimental ZIPs stay in external storage.

```sh
D=${WIREVM_DATA:-../external-data/wirevm}
F=experiments/e13_dialogue
G=experiments/e14_pairs
python "$G/verify_pairs.py" > "$G/pairs.json"
python "$G/trace_public.py" "$D/models/social-browser.zip" > "$G/trace-public.json"
for reader in rvss brainvss; do
  node "$G/nuance.mjs" "$reader" "$D/models/social-browser.zip"
  WIREVM_GUARD=1 WIREVM_PANEL="$G" node "$F/panel.mjs" "$reader" "$D/models/e13/aligned-4000/browser.zip" "$G/base-$reader.json"
done
python "$G/pairs.py" "$D/models"
python "$G/pairs.py" "$D/models" --context
bash "$G/eval.sh" pairs-25 pairs-100 context-25 context-100
node "$G/recall.mjs" "$D/models/e13/aligned-4000/browser.zip" "$G/base-recall.json"
for name in pairs-25 pairs-100 context-25 context-100; do
  model="$D/models/e14/$name/browser.zip"
  node "$G/recall.mjs" "$model" "$G/$name/recall.json"
  node "$G/nuance.mjs" rvss "$model" "$G/$name/nuance.json"
done
python "$G/pairs.py" "$D/models" --polarity
bash "$G/eval_polarity.sh"
python "$G/nuance.py" > "$G/nuance.json"
python "$G/report.py" > "$G/results.json"
```

The final two commands use the saved judgments. If generation changes, review new texts in
tone.csv and update the affected per-turn verdict files with report.py. The latter checks
a digest of each prompt and answer before aggregation.
