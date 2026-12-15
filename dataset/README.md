# Syntax datasets

We checked the [toolVSS v1 training selection](toolVSS/v1/manifest.csv) against the original loader.<br>
All 14,845 turns match in content and order across memory, conversation and catalog modules.<br>
Keep only the selection and module fingerprints here. The [compressed data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/2dde35970341747438e4869b769e0c00c9a36b41) live in sop-llm-dataset.

The [trainer](../experiments/e42_toolvss/train.py) replays each turn before
fitting. The catalog requires the E41 fixtures and the conversational options
reference existing SODA modules. Source evidence alone is excluded.

## Earlier free dialogue corpora

The [final dataset snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/tree/bad58ecfbfa12356ef280c9ea4aff0da5ab0993b) adds everyday dialogues, jokes and riddles.
The [additional E31 modules](../experiments/e31_breadth/README.md) include both breadth-*-v1 and additive breadth-*-v2 records.
The [E29 dataset snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/tree/3eb03548c9fcda4327d4be7c0b1ab8beefcbd774)
adds facts-*, enwiki-* and commons-* modules. Attribution and history links are in the
source tables beside the compressed CSV parts. The source digests are pinned here.

The [E27 snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/commit/778c5a18b9172216ca3fcae1d6f9841e550fd8d7)
adds scene-activity-v1, scene-travel-v1, scene-animals-v1, scene-belongings-v1 and scene-events-v1.

The [E24 snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/commit/66e8517257a117b5bbc9a74e07d2b6598233b809)
adds ten independent skills-*-v1 domains and the compressed patterns in skills-v1.csv.gz.
Use the [controlled diagnostics](../experiments/e24_hundred/README.md) separately from free chat.
The E25 [source list](../experiments/e25_point/modules.csv) identifies the exact training subsets
and the family of each source. SODA shards are ordered by source, without topic labels.

The [E23 snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/commit/079aae6a72d32b564d9a56966337bc7c5b2b2a12)
adds knowledge-objects-v1, knowledge-wiki-v1, knowledge-humor-v1 and knowledge-dialog-v1.
Each has a sources.csv.gz attribution index. The E23 reader verifies its digest.
The [dataset README](https://github.com/ml-circuits-research/sop-llm-dataset/blob/079aae6a72d32b564d9a56966337bc7c5b2b2a12/README.md)
documents provenance and licenses. Only the dialogue extension joins facts into two-sentence answers.

The loader also accepts an absolute checkout path in `SOP_LLM_DATASET`. It verifies the
pinned manifest and checks the uncompressed content before yielding examples. A local
conversion can stage plain CSV parts temporarily. Partial local shards fail validation.
The [verified snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/commit/f114da32f844b7897f2b9c8967e7b008a47bdd8b)
includes the two initial samples and all 145 scale shards. Run
`python spark/soda-export.py --end 145` to reproduce the scale export from a local conversion.
The end index is exclusive.

Each directory is independent. Select a comma-separated list with `--data`. Remove a domain from that list
to exclude it. The suffix `pilot` identifies the rVSS sample. The suffix `spacy-v1` identifies the larger
spacy-direct sample (spaCy 3.8.16, en_core_web_lg 3.8.0). They overlap. **Never mix the two versions as
separate examples.** Their manifests identify the reader, input counts, exclusions and SHA-256 of the
concatenated parts in filename order.

One UTF-8 CSV record per sentence, 999 records plus the header at most. Columns are the item digest,
train/test split, zero-based turn, role, zero-based sentence, normalized text and SOP. Items can span files.
Wire declarations share a line. `wirevm.corpus.multiline` restores wire breaks outside quoted strings before
soplang-nlu validation. Empty SOP records preserve failed readings for audit. An incomplete item is excluded
from sequence training. The decoder can learn from its valid sentences. Splits are fixed by whole item, so
common short sentences can recur. The decoder test excludes training sentences and repeats.

`review-soda/pending.csv` is outside the training sets. It holds the alternate readings that differ by
soplang-nlu's core comparison. Group numbers point to the first equivalent reader column, starting at zero.
A value of -1 indicates an invalid reading. Hide the reader names and randomize the alternatives before judging.
Keep the original snapshot and record adjudicated changes as a new version.

## Provenance

The raw sources, intermediate files, temporary reader caches and training checkpoints stay under
`../external-data/wirevm`. The source revisions and file names are pinned in [fetch-chat.sh](../spark/fetch-chat.sh).
The CSV adaptations normalize spaces, segment text, add roles and split identifiers and annotate with soplang-nlu.

* [SODA](https://huggingface.co/datasets/allenai/soda), Kim et al., Allen Institute for AI,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English social dialogues.
* [smol-smoltalk](https://huggingface.co/datasets/HuggingFaceTB/smol-smoltalk), Hugging Face TB,
  [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). User and assistant turns.
* [TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories), Ronen Eldan and Yuanzhi Li,
  [CDLA Sharing 1.0](https://cdla.dev/sharing-1-0/). Short stories.

These labels describe the source datasets. Preserve the applicable source terms and attribution with derivatives.
The older `datasets/` and `readings/` fixtures are retained for reproducing earlier experiments.

## E10 assistant data

All fourteen modules use spacy-direct and the same CSV layout. The [audit](../experiments/e10_chat/audit-data.json)
counts usable items and round trips. The [reader validation](../experiments/e10_chat/validation.json)
covers nonempty readings. Source scripts create raw inputs outside this checkout.

* [everyday-spacy-v1](../spark/select-dialogue.py) contains the English everyday conversations
  in the four pinned smol-smoltalk shards, excluding the first 2,000 rows of shard zero used in E9.
  This is published training material. The conversations may be synthetic and the answers can contain
  errors or unjustified claims of live access. It is unsuitable as a factual reference.
* [instruct-*](../spark/select-instructions.py) uses four other smol-smoltalk source labels with the
  same exclusion. The modules are advice (smol-magpie-ultra-short), questions (openhermes-50k),
  constraints (smol-contraints) and rephrase (explore-instruct-rewrite). They retain the first pair
  subject to length and content filters. The source labels are approximate topic descriptions.
* [dialogue-memory, dialogue-writing, dialogue-service and dialogue-social](../spark/assistant-data.py)
  and [dialogue-website](../spark/scope-data.py) are original, authored English training exercises with
  variations. Their template families and many replies occur on both sides of the split. The test split
  measures interpolation within those families. It does not measure open conversation.
* [dialogue-limits](../spark/scope-data.py) reuses only training questions from everyday, advice and
  questions, paired with an expression of uncertainty. This is an intentionally narrow specialist
  control. Its labels can conflict with the original answers. Exclude the original three modules from
  this fine-tuning stage. Its test split is not independent of the base material.
* [dialogue-current and dialogue-context](../spark/context-data.py) cover live information limits
  and transformations of existing exercise prompts. Context draws its source turns only from the
  training split of the original five exercise domains. Its test split is also dependent on those
  earlier training sets. Neither module is used to establish independent generalization.

The [overlap check](../experiments/e10_chat/overlap.json) reports normalized matches against training
prompts by one-based row number, excluding headers. This does not detect paraphrases.

[dialogue-follow](../spark/follow-data.py) adds support follow-ups, topic changes and updated
references using only training inputs from the other exercises. The independent `follow.csv` probe
has different wording. It was authored before the follow-up data generator, so these are development
measurements. See [the review summaries](../experiments/e10_chat/reviews.json).

### E11 extended dialogues

`scale-soda-0000` through `scale-soda-0031` continue the same SODA source after the initial
20,000 raw dialogues. [The importer](../spark/scale-data.py) groups complete conversations into
modules of at most one million whitespace-delimited source words before splitting and validation.
Every conversation has a stable content-based split. Sources, licences and reader versions are in
the individual manifests. A blank SOP cell denotes a failed reading. Keep that row for inspection
and exclude the whole conversation when training wireVSS. The decoder uses aligned sentences
independently. See [validation counts](../experiments/e11_scale/audit.json) and [procedure](../experiments/e11_scale/README.md).

### E12 social practice

[Social practice](../spark/social-data.py) is an authored English small talk domain. It contains
variations of conversational prompts and responses, including two-turn exchanges.
The [audit](../experiments/e12_social/audit.json) checks all saved readings and the absence of
exact prompt overlap with the development panel under the documented normalization. The split
does not hold out whole template families. See [limitations](../experiments/e12_social/README.md).

### E13 dialogue continuity

[Value transfer](../spark/dialogue-values.py) and [longer conversations](../spark/dialogue-continuity.py)
are English practice modules written for training. Their targets are deliberately concentrated.
Use the [response counts](../experiments/e13_dialogue/diversity.json) alongside wire totals.
The [experiment](../experiments/e13_dialogue/README.md) also reuses short prefixes from previously
annotated SODA training shards. This is additional exposure to existing material.

### E14 dialogue pairs

[Social contrasts](../spark/dialogue-pairs.py), [literal recall](../spark/dialogue-recall.py)
and [adjective contrasts](../spark/dialogue-polarity.py) contain adjacent pairs of English
practice dialogues. Keep the two arms together. Both have the same content-based split.
The [pair audit](../experiments/e14_pairs/pairs.json) checks this invariant and reports normalized
prompt overlap with the development panels. See [E14](../experiments/e14_pairs/README.md)
for the scope of these template-based tests.

### E15 TinyStories

`scale-stories-0000` and `scale-stories-0001` extend `stories-spacy-v1` for the
[paired story experiment](../experiments/e15_stories/README.md). They use the pinned
[TinyStories source](../spark/scale-data.py) under CDLA-Sharing-1.0. The story texts
were segmented and annotated with spacy-direct. The [audit](../experiments/e15_stories/audit.json)
records incomplete readings and validation totals for each shard.
