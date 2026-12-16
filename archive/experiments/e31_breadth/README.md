# E31 · Additional source-linked articles for the common run

We extracted 143,480 English Wikipedia definitions from ten additional shards.<br>
The [literal audit](coverage.json) and alternate readers restored all 5,681 initially excluded examples.<br>
Include the entire selection in all six E29 variants. No separate repetition experiment is running.

## Final mixture

[Dialogue](dialogue.py), [source selection](conversation.py), [jokes and riddles](playful.py)
and [mixing](mix.py) expand the shared run to 436,857 examples. See the [training
inventory](final/inventory.json) for exact counts by module and [validation](final/verified.json)
for all 13,652 batches. The final vocabulary contains 98,654 literals. We keep
raw downloads and vector caches in external-data. The [dataset repository](https://github.com/ml-circuits-research/sop-llm-dataset/tree/bad58ecfbfa12356ef280c9ea4aff0da5ab0993b)
contains modular reader outputs with compressed CSVs and source attribution.
The [combined manifest](sources.json) is an intermediate step.
Use [final/sources.json](final/sources.json) to reproduce training.

## Scope and corrections

The [dataset snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/tree/311ac1e2777c4ef98406b95ff64dc0891cb87cce)
contains 137,799 examples in nine original modules plus 5,681 in thirteen additive
modules. The page IDs are disjoint. The 143,480 are selected short definitions
from ten shards using [article filters](select_wiki.py). The selection excluded
held-out titles and favored familiar vocabulary in the predicate before parsing.
It represents a subset of Wikipedia. These examples contribute 1,707,445 wires
and 1,052,177 targets to every pass through the combined corpus.

An initial word filter split hyphenated terms into separate words. The actual SOP
representation often keeps the whole string. Of 5,674 rejected answers, 5,592
were missing only hyphenated values. [Replaying](union.py) with the union of the
3,544 missing literals recovered all 5,674. The other seven answers initially had
no valid reading. Six passed rVSS and one passed brainVSS. They collectively
required one more literal, bringing the article-stage inventory to 56,784.
A further 104,370 original examples rely on exact values available from the
request. The copy labels are representable even when the base list lacks a name.

[combined.py](combined.py) derives the necessary additional literals from actual
SOP slots across training targets after accounting for available copy positions.
It checks each source digest, disjoint page IDs, the number of targets and every
label. The predictor architecture has no fixed 53,239-value ceiling. An older
controlled plan with a smaller repeated subset was dropped before optimization.

## Provenance

Each normalized answer was checked against the first paragraph of a pinned shard.
The source CSV uses a zero-based row and character offsets with an exclusive end.
[Article audit](article.py) separately checks the length and reference scope of
Simple English Wikipedia's Earth article. Its 180 segments come from the repository
sentence splitter. A valid reading does not establish semantic correctness.
These source identifiers support an offline audit. They are absent from prediction.

From the repository root, prepare E29 first to obtain its intermediate vocabulary.
Run `bash experiments/e31_breadth/prepare.sh` for the intermediate cache, followed by `bash experiments/e31_breadth/mix.sh` for final validation,
then use [E29 run.sh](../e29_facts/run.sh) for training. For raw regeneration
use fetch.sh, select_wiki.py 10, provenance.py, read.py, publish.py, literals.py,
union.py and recover.py in order. Use spacy-direct with en_core_web_lg and a
shared WIREVM_CACHE for the E31 readings. [Shard hashes](shards.json) identify
the original corpus. Reading from the pinned compressed CSVs bypasses raw extraction.
