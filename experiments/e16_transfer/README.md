# E16 · Does more pretraining improve free chat?

**In progress.** The [training report](train.json) lists the full plan and the completed waves
at the time of the snapshot. Use [verified counts](volume.json) for actual exposure.
The [source audits](audit.json) can run ahead of training. Only the completed total in
volume.json counts towards the current comparison. Long-term transfer results are pending.

## Review guide

1. [Continuation](extend.py) resumes the E11 pure-10 optimizer, weights, RNG and step counter
   before the social exercises. It adds the rest of the pinned SODA file through shard 0144.
   The 12.9M wireVSS predictor and its 24,576 literal vocabulary stay fixed in size.
   Training uses the [same streaming loop](../../wirevm/stream.py). Each completed wave has
   an external int8 ZIP. A failed process can resume at the last complete wave.
2. [Selection](mine.py) filters adjacent SODA training turns in the first 32 shards, in either
   speaking direction. These are human dialogue roles in a synthetic corpus. The filter aims
   for short social reactions and questions. Some exchanges still presume shared experience.
   [Counts](selection.json) include 116,159 inputs and 87,839 normalized replies. This stage
   reuses observed data. The [practice batches](prepare.py) include E12–E14 exercises and
   preserve pairs. Exact normalized prompts from the panels are excluded here. Ordinary
   pretraining can contain the same prompts or related scenarios. The audit's panel_hits
   counts occurrences against all three panels and the contrast and adjective probes.
3. [Adaptation](adapt.py) applies the same assistant curriculum to snapshots 10 and 39.
   Both receive a mixed pass, then one additional focused pass through the exercise modules.
   The [batch manifest](batches.json) counts the main wires and extra context positions
   separately. [Endpoint evaluation](endpoints.sh) generates full conversations with the
   same reader inputs and decoder. The [new panel](cases.csv) was fixed before this run.
4. [Browser search](../../browser/search.mjs) is optional. The default continues to use greedy
   wireVSS. See [the runtime](../../browser/chat.mjs) for cache truncation and branch isolation.
   The search keeps the original path and tries up to three alternatives, each changing one
   early legal choice before continuing greedily. A copy in the original path suppresses
   branching when that reply validates. Native validity alone cannot establish relevance.
   The scorer combines the E13 lexical alignment, its difference against an empty current
   message with prior exchanges retained, a two-choice local cost, and penalties for prior
   sentence reuse, drift and incomplete termination. The coefficients are heuristic.
   The empty control changes position as well as content. The cost omits the tail of the
   vocabulary. It is a proxy for uncertainty.
5. [Vocabulary associations](lexicon.py) use smoothed co-occurrence counts over observed
   literal values. The [optional scorer](../../browser/associations.mjs) rewards direct overlap
   and associated terms with a factor of 0.3 per older user message. It has no negation logic.
   The lexical bonus stays off for the primary endpoint comparison.

## Preliminary search check

On the E14 polarity-100 model, [fixed candidate sets](polarity/fresh-search.json) gave
13 natural first choices, 15 with search, 15 with added overlap and 14 with associations
among 41 social turns. Some natural answer was available on 19 turns. These are subjective
[per-option labels](polarity/options.csv) by a single reviewer, with the same preceding search
history for every rescoring rule. The first choice in this analysis can differ from a fully
greedy session due to earlier turns. See [ranking](polarity/ranking.json) and separate
[free greedy](polarity/fresh-greedy.json) and [free lexical](polarity/fresh-lexical.json)
sessions. These results provide no release decision. The demo still uses E12.

## Run from the repository root

Use the [Spark setup](../../spark/README.md), E11 pure-10 training state with optimizer,
decoder-scale and a sibling nlu-demo build. The first three commands after setup can run in
separate processes. Training waits for the CSV manifests. Verification checks native syntax
and round trips independently. The external directory holds intermediate caches and weights.

```sh
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
python spark/scale-data.py --sources soda --start 32 --jobs 11
python "$I/extend.py" "$D/models"
CUDA_VISIBLE_DEVICES='' python "$I/verify.py"
python "$I/volume.py" > "$I/volume.json"
python "$I/mine.py"
python "$I/lexicon.py"
CUDA_VISIBLE_DEVICES='' python "$I/prepare.py"
bash "$I/endpoints.sh"
bash "$I/evaluate.sh" "$D/models/e14/polarity-100/browser.zip" "$I/polarity"
node "$I/rescore.mjs" > "$I/polarity/ranking.json"
```

The comparison script verifies each stored judgment against the input and answer text. A
different candidate pool requires new ratings. For vocabulary-assisted generation pass
`lexical` as the mode to panel.mjs. Use `single` to compare the one-path implementation
against `greedy`. The published ZIP is independent of these experimental runs.
