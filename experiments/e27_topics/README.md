# E27 · Can a new wire carry the topic forward?

We trained E18 on five modules of subject changes and paired developments, alternating with E18 practice.<br>
At pass four, rVSS matched both developments for 65/80 familiar prompt frames and 3/80 new ones.<br>
Keep these models for research. Discuss the gaps before changing the curriculum or demo.

## Data and training

[Five compressed domains](https://github.com/ml-circuits-research/sop-llm-dataset/tree/778c5a18b9172216ca3fcae1d6f9841e550fd8d7/dataset)
cover activities, travel, animals, belongings and events. [Authoring](domain.py)
creates English dialogue only. [Preparation](make.py) excludes normalized panel
prompts, deduplicates user sequences within each domain and uses spaCy-direct.
[Sources](sources.json) count 13,965 examples, 213,482 logical wires and 81,737
final answer wires per pass. Earlier assistant messages form context. Each example
has a checked topic pointer. Sixteen of the 194 subject values are outside the
predictor vocabulary. This specialized training always rewards a topic reference.

[Training](learn.py) alternates batches of up to 32 scenes and 20 E18 practice
examples. All weights of the predictor change. Eight passes gave 6,992 updates
including 653,896 scene and 795,163 practice targets. decodeNL stays fixed.
[Interpolation](interpolate.py) blends the E18 and pass-one weights before export.
No response templates, scoring rules or external encoders enter generation.

## Measurements

[Probe](probe.py) runs the same 80 topics with two opposite follow-ups, one pair
per topic. Half are withheld from the scene modules, though pretraining can
contain them. Each opening is fixed across both branches. The second user message
omits the subject. [Control](phrasing.py) uses frames from training. Both opening
and follow-up text change between tests. This is a transfer diagnostic with only
five domain-specific update pairs per condition. The openings may also differ in
meaning and difficulty. It is not an estimate for unrestricted chat.

[Scoring](meaning.py) checks the complete decoded text against recognized answer
frames for the given domain, exact topic and development, ignoring punctuation
and case. Opposite means a recognized frame for the reverse outcome. All other
answers remain unclassified, including reasonable paraphrases. The last column
requires both branches. [Breakdown](meaning.csv) includes both readers and every
domain. Rows below use rVSS unless marked otherwise.

| Pass | Prompts | Mentions / 160 | Matched | Opposite | Unclassified | Both / 80 |
|---|---|---:|---:|---:|---:|---:|
| E18 | new | 0 | 0 | 0 | 160 | 0 |
| 1 | new | 104 | 43 | 44 | 73 | 4 |
| 2 | new | 67 | 38 | 13 | 109 | 16 |
| 4 | new | 74 | 22 | 35 | 103 | 3 |
| 4 | practice | 145 | 145 | 0 | 15 | 65 |
| 4, spaCy | new | 64 | 14 | 35 | 111 | 0 |
| 4, spaCy | practice | 144 | 144 | 0 | 16 | 64 |
| 8 | new | 75 | 44 | 19 | 97 | 16 |
| 8 | practice | 141 | 141 | 0 | 19 | 62 |

[Novelty](novel.py) checks subject-bearing features against 153 pretraining,
six practice and five new source modules, all roles and all splits. It verifies
each source digest. E16 selected pairs come from these sources. A local wire
ignores IDs and reference destinations, retaining type, repeated ordered keys,
typed values and case-folded literals. A lexical edge includes the two linked
literals, roles and relation. A circuit retains ordered relative references.
Each count is replies containing at least one such new feature. These categories
overlap. New values alone can generate new combinations.

At pass two with new prompts, 5 of 38 strict matches contained a new topic wire,
13 a new lexical edge and 19 a new circuit. For example, after “Let me tell you
about my little otter.” and “It escaped and we still cannot find it.” the reply
was “I hope you find your otter soon.” The nominal with dependent “your” and
head “otter” was new. In a separate pair about Perth the same opening led to
“What did you like most about Perth?” after an enjoyable trip and “I am sorry
you missed your trip to Perth.” after cancellation. Both circuits were new.
These observations demonstrate composition within familiar response patterns.

The masked social development review [after passes one and two](wave-1/comparison.json)
found 58 and 57 plausible turns out of 131 versus E18's 96. Specific details
rose from 2/77 to 11 and 8. An example of incorrect binding after a missing dog
was brought back by a neighbor was “I am glad you found your neighbor.”
[Half and three-quarter interpolation](wave-2/comparison.json) gave 83 and 67.
The coding assistant graded anonymous shuffled histories. No grades were used
for training. Passes four and eight have raw social panels awaiting joint review.
These are development observations only.

## Commands

Use the E18 caches and a sibling dataset checkout. Set PYTHONPATH to the
repository root, WIREVM_READER to spacy-direct for preparation and WIREVM_CACHE
to an external directory. To train a subset, pass one or more full scene module
names to learn.py. The subset goes into its own checkpoint directory.

```sh
W=experiments/e27_topics
CUDA_VISIBLE_DEVICES='' python "$W/make.py"
CUDA_VISIBLE_DEVICES='' python "$W/learn.py" build
python "$W/learn.py"
python "$W/interpolate.py"
EXPERIMENT="$W" MODEL_GROUP=e27 bash experiments/e20_generalize/eval.sh scene1 scene2 scene4 scene8 half threequarters
python "$W/probe.py" prepare
python "$W/probe.py" brief scene1 scene2 scene4 scene8 half threequarters
python "$W/phrasing.py" prepare
python "$W/phrasing.py" brief scene1 scene4 scene8
python "$W/novel.py"
python "$W/meaning.py" brief scene1 scene2 scene4 scene8 half threequarters
```
