# E15 · TinyStories as a control

We trained wireVSS and BPE on the same TinyStories sample.<br>
Without a repetition guard, both models repeated on all 12 prompts after four passes.<br>
Keep a matched BPE control when comparing free dialogue.

How much of the failure comes from limited training on one task? We trained two predictors
from scratch on the same stories, in the same batches, with the same number of optimizer updates.
We measured both continuation selection and free generation. This local test differs from the
[original paper's evaluation](https://arxiv.org/pdf/2305.07759). No published model was used.

## Data and controls

[Training counts](results.json) exclude incomplete stories and skip repeated IDs across sources.
The first 1,796 stories have 206,489 wires in 28,454 circuits. They previously accounted for
about 0.8% of the 25,795,125 wire exposures in the mixed E11 run. In E15 we used four passes
through this set, then one pass each through 5,402 and 4,906 additional training stories.
Total exposure was 2,093,427 wires across 12,104 distinct stories containing 1,473,960 wires
in 204,361 circuits. Seven incomplete stories in the last shard were excluded. See [audit](audit.json).

Both causal transformers have six layers, six heads, width 384, no dropout, AdamW at 0.0005,
seed 37, batches of up to 20 stories. The [comparison](compare.py) uses 12,900,672 predictor
parameters for wireVSS and 12,848,640 for byte-level BPE. The former predicts wire factors using
a GRU with 160 positions of wire and control history, SOP Lang syntax from spacy-direct and
2048 + 384 VSA features. The latter has 512 token positions. Both vocabularies were fixed from the
first training subset, with 7,905 wire literals and 5,220 BPE codes. About 0.38% of the later
wire actions map to unknown. The experiment does not equalize compute, effective context,
preprocessing, decoder cost or output units. Compare loss trends within a representation only.

## Results

For each pair, give each model the two opening contexts and both candidates. Score the two
possible assignments by total conditional negative log likelihood over the continuations.
The lower sum wins. Both candidates appear once on each side. This reduces bias toward generic
replies. A model can often solve the first task by matching character names. All scores use
teacher forcing without decodeNL. Each group of four CSV records stores AA, AB, BA and BB.

| Stage | Updates | Different stories, wire / BPE out of 101 | Same story, wire / BPE out of 512 |
|---|---:|---:|---:|
| Pass 1 | 90 | 52 / 61 | |
| Pass 2 | 180 | 74 / 84 | |
| Pass 3 | 270 | 82 / 92 | |
| Pass 4 | 360 | 89 / 97 | 354 / 388 |
| First extra shard | 631 | 92 / 98 | |
| Second extra shard | 877 | 95 / 100 | 410 / 443 |

Different stories uses 202 held-out openings of three sentences and their fourth sentences,
with in-training weights. [Same story](within.py) uses int8 checkpoints and 512 other held-out
stories from the two new shards. It pairs sentences 1–3 and 6–8 with 4 and 9 respectively.
Both tests limit the length of the source segments and require complete readings. The harder
test was added after viewing the easier one. On its last checkpoint BPE alone was right 68 times,
wireVSS alone 35 times. The [paired exact test](summary.json) is descriptive, with one training
seed and multiple comparisons. [Earlier predictors](transfer.json) scored 53/101 for E11 pure-10,
45/101 for E12 social and 59/101 for E14 pairs-100 on the easier exercise.

[Greedy samples](more-2-samples.json) from the first twelve held-out prompts still show unrelated
and recurrent continuations. Without a repetition guard, 9/12 wire and 7/12 BPE outputs repeated
a sentence or contained a trigram at least three times. Both had 12/12 at passes one and four.
[Generation](continue_story.py) uses up to three sentences with caps of 54 prediction steps or
72 tokens. Only the wire samples use the separate E11 decodeNL model, which may have seen
related material. The small sample and different caps limit comparisons. The data show a
training effect, a remaining advantage for BPE on within-story matching, and poor greedy
generation for both. Dialogue quality and scaling to larger models remain open.

## Reproduce

Use the [Spark setup](../../spark/README.md), Python tokenizers and the E11 decoder for samples.
The saved syntax CSVs suffice. To recreate the two new shards from the pinned external data,
run `python spark/scale-data.py --sources stories --start 0 --end 2 --jobs 10` with spacy-direct.
The checkpoints are experimental int8 ZIP files in the external model directory. The BPE
checkpoints use the tokenizer saved next to the stage folders.

```sh
H=experiments/e15_stories
D=${WIREVM_DATA:-../external-data/wirevm}
python experiments/e13_dialogue/audit_practice.py scale-stories-0000 scale-stories-0001 > "$H/audit.json"
python "$H/compare.py" "$D/models"
python "$H/within.py" "$D/models"
for tag in pass-1 pass-4 more-2; do
  CUDA_VISIBLE_DEVICES='' python "$H/continue_story.py" "$D/models" "$tag"
done
python "$H/summary.py" > "$H/summary.json"
# Optional, also requires the earlier E11 and E14 checkpoints
CUDA_VISIBLE_DEVICES='' python "$H/transfer.py" "$D/models"
```
