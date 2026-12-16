# E11 · Training volume and conversation

We varied the number of training wires with a fixed final dialogue exercise.<br>
Useful replies on 20 prompts went from 7 to 8 to 6 across the last three matched checkpoints.<br>
Track small-talk plausibility and practical usefulness separately.

The target is a useful reply that follows the user's instructions. A conversational reply can
be valid even when none of its wires match the recorded continuation. We examine free answers
first. We keep a separate test with known history to locate prediction errors.

## What varies

[Training log](train.json) records one pass, in groups of four sources, from a random seed of 37.
A wave is a group of sources. The exported `epoch` field counts completed groups. Word counts
include both speakers and are split on whitespace. `positions` counts supervised next-wire and
control decisions on the responding side. Stories are single-speaker continuations. In SODA we
treat the first speaker as the user and all others as the responding side. This teaches plausible
conversation between people, including role play. It gives limited evidence about helpfulness
as an assistant. The final waves introduce dialogue exercises. A jump there cannot be attributed
solely to the number of words. The [raw inventory](inventory.json) includes material outside this run.

The predictor has 12,900,672 trainable parameters. It takes 2,048 structural VSA components and
384 bipolar lexical features bundled from lowercased values. Controls have their own points.
The schema provides types, key roles, allowed values and references. Repeated slots have distinct
addresses. The six-layer causal Transformer has width 384 and a history of 160 positions.
A GRU generates the factors of a point, including relative references and literal copies. At
inference the schema restricts the choices. The predictor composes each point, and a separate
unbinder reconstructs a wire. This allows new combinations. The [24,576 literal values](vocabulary.json)
are fixed from training splits of the original 16 domains, including domains introduced later.
There is no answer index, external semantic encoder or tool use in E11. The SOP reader is external.
All main checkpoints use the same E10 decodeNL so the comparison isolates the predictor.

## Evidence

* `wave-N/short.json` contains 20 free replies across eight development sessions. The prompts
  come from E10, including its exercises and transfers. Only the user's readings are replayed.
  Subsequent turns see generated replies. Some scripted follow-ups assume an answer that the
  chatbot may never have given.
* `wave-N/opening.json` contains independent continuations of eight held-out questions each from
  Everyday and SODA. Take the first user request of at least four words in each selected conversation.
  The model gets only that request. The evaluator does not need the dataset's next turn.
* A reviewer reads the answer in context. Useful means coherent, appropriate, grounded and
  compliant. A partial answer makes concrete progress but misses something. Wrong includes
  incoherence, invented facts, empty generic chatter and irrelevance. An explicit refusal to guess
  is recorded as abstention unless it directly satisfies the request. Punctuation and word order
  matter only when they change meaning or violate an explicit instruction. Verdict CSVs record
  the hash of each prompt and answer. These are small, subjective development panels.
* `*-stages.json` shows the proposed circuits, literal order before and after decodeNL, native
  validation and a second reading. Native validity and round trips alone cannot establish relevance.
* [Diagnostic curve](curve.json) uses 192 fixed test conversations per domain. The scorer supplies
  the real prefix, including previous factors in a wire. It measures negative log likelihood per
  decision (lower is better, copy source scored separately) and exact recovery of every factor in
  the wire before schema masking. Unknowns fail exact recovery. The intervals are paired bootstrap
  2.5% and 97.5% quantiles over 2,000 samples of conversations. The two columns are relative
  reduction of loss in percent and gain in exact wires in percentage points. Intervals describe
  sampling of these conversations, with a single training seed, repeated looks and changing mix.
  `factors.json` is an additional small train/test breakdown of individual decisions.
* `matched-N` controls for instruction exposure. Start from the corresponding quantized export
  before the dialogue modules. Train twice on the same eight modules with identical order, seed,
  fresh optimizer and learning rate. Keep these separate from the main trajectory. This controls
  the last training stage. Earlier sources and the number of updates still vary.
* The [decoder comparison](decoder.json) starts with reference SOP circuits and excludes training
  texts of both older decoders. The scaled comparison excludes all additional aligned training
  texts by SHA-256 and re-samples the same eligible pool for all three. Exact text, literal
  conservation and order are reported separately. Order uses the alignable subset.

## Reproduce

Use the [Spark setup](../../spark/README.md) from the repository root. The processed CSVs suffice
for training. To regenerate the additional readings from the original SODA Parquet file, run
`python3 spark/scale-data.py --sources soda --end 30`. To regenerate the raw inventory from all
local sources, run `python3 spark/inventory.py > experiments/e11_scale/inventory.json`.

Use a separate working copy for new results. Move the archived E11 JSON files and wave and matched
result folders out of the new run directory before launching the watchers. They recognize existing
reports as completed work. Keep the two parent decoders under the external model directory as
described in the E10 procedure. Both can be trained directly from CSVs.

```sh
E=experiments/e11_scale
D=${WIREVM_DATA:-../external-data/wirevm}
python3 "$E/data_check.py"
python3 spark/vsa-lex.py > "$E/vocabulary.json"
# Start the watcher before training to snapshot each completed wave.
spark/watch-scale.sh &
watcher=$!
spark/pretrain.sh
wait "$watcher"
# Use spark/pretrain.sh --resume for an interrupted main run with the same plan.
for script in curve free opening; do
  CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 python3 "$E/$script.py" --models "$D/models"
done
python3 "$E/matched.py" --models "$D/models"
for folder in "$E"/wave-* "$E"/matched-*; do
  for panel in short opening; do
    python3 experiments/e10_chat/audit.py "$folder/$panel.json" > "$folder/$panel-stages.json"
  done
done
python3 experiments/e10_chat/inspect_dialogue.py "$D/inspect.html" "$E"/wave-* "$E"/matched-*
```

Read the dialogues before recording verdicts with `review.py N GRADES --suite short` (or
`--suite opening`, with `--matched` for the exposure control). Supply one letter per turn,
u for useful, p for partial, x for wrong, a for abstention. Regenerate the inspector afterwards.

```sh
python3 spark/decoder-pairs.py "$D"
python3 spark/decoder-train.py "$D"
CUDA_VISIBLE_DEVICES="" python3 "$E/decoder.py" "$D/models" > "$E/decoder.json"
CUDA_VISIBLE_DEVICES="" python3 "$E/decoder.py" "$D/models" --scaled > "$E/decoder-scaled.json"
python3 -m wirevm.converse --models "$D/models/chat-vsa-scale.zip"
```

Raw inputs, optimizer state, cached readings, aligned pairs and experimental ZIPs stay in
`../external-data/wirevm`. An experimental bundle contains a quantized wireVSS and a decodeNL
with digests. It still needs the separately installed soplang-nlu reader for new text.

## Prompt overlap and a valid alternative

Run `python3 experiments/e11_scale/overlap.py > experiments/e11_scale/overlap.json` after
the first free panels and `python3 experiments/e11_scale/results.py` after reviews and audits.
[The overlap report](overlap.json) compares whole conversation IDs across splits and checks
user turns after lowercasing and whitespace normalization. The test conversations are distinct.
Three opening prompts and one short prompt also appear as user turns in training.
The [review table](results.csv) therefore includes a common stricter subset of 13 opening prompts
and 19 short turns unseen verbatim across the entire plan. Paraphrases and related templates may
remain. The 111 repeated training IDs count towards volume as exposures.

In [matched-6](matched-6/opening.json), opening 11, the user says “Hey, thanks for coming out
today. I really appreciate it.” The model replies “You are welcome.” The held-out SODA speaker
says “No problem. How are you doing?” No complete wire matches. The reply receives full credit
for appropriateness. This user's wording had already appeared seven times in the training modules
through wave 6, so the stricter subset excludes it.

## Wire counts and the extra SODA control

Use [wire volume](volume.json) as the main scale axis. A circuit is one sentence reading.
Counts include logical occurrences across all complete training items, with no extra credit for
overlapping windows. A supervised position is a response wire, sentence end or turn end. The volume
script checks each wave against the independent training counters. On the main run, 24,824,875
wires in 4,150,012 circuits include 12,565,740 target wires. The volume count includes 111 repeated
training items. Raw word counts are retained to compare the imported domains.

The extension forks wave 9's saved training state and replaces the remaining schedule with
SODA 0028 to 0031, without changing the optimizer or replaying the first nine waves. In
[pure-10](pure-10/curve.json) there are 25,795,125 wires in 4,294,738 circuits and 12,990,423
target wires. Loss per decision still fell on both reference panels. On 20 free turns with the
same final dialogue exercises, useful replies changed from 7 to 8 to 6 at 20,534,458,
23,166,157 and 25,795,125 pretraining wires. These are small panels and only the last three
stages have this common SODA continuation. There is no evidence of a stable gain in practical
helpfulness there. [E12](../e12_social/README.md) changes the primary criterion to social plausibility.

For reproduction, save the file `training.pt` alongside the wave 9 snapshot as soon as its
report exists, before wave 10 completes. The additional modules are committed. To prepare them
from raw sources use `python3 spark/scale-data.py --sources soda --start 30 --end 32`.
After wave 12 run the following in the Spark environment.

```sh
E=experiments/e11_scale
D=${WIREVM_DATA:-../external-data/wirevm}
python3 "$E/data_check.py" --count 32
python3 "$E/extend.py" "$D/models"
CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 python3 "$E/control.py" "$D/models"
python3 "$E/control.py" "$D/models" --matched
python3 "$E/social.py" "$D/models" wave-8 wave-9 wave-10 wave-11 wave-12 matched-8 matched-9 pure-10 matched-10
python3 "$E/volume.py"
CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 spark/scale-panels.sh matched-8
CUDA_VISIBLE_DEVICES="" python3 "$E/redecode.py" "$D/models"
```

Run the two-panel audits also for pure-10 and matched-10. Use `--pure` for the pure control
review. The control uses the original fixed decoder. [Re-decoding](redecode.json) holds every
predicted circuit fixed while changing only the realization model. On the new reference
[decoder panel](decoder-scaled.json), the larger decoder preserved all literal occurrences in
2,048 of 2,048 examples and recovered original token order on 1,879 of 2,037 alignable pairs.
