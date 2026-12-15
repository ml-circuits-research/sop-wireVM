# E33 · Public evaluation tasks

We prepared fourteen public splits with 24,630 examples for six E29 variants and a separate GPT-2 small reference.<br>
The first seven splits have 51 cases with missing readings. Candidate length and vocabulary coverage are recorded separately.<br>
Compare local scores on common cases. Avoid claiming published GPT protocols or a shared token perplexity.

The [GPT-2 paper](https://cdn.openai.com/better-language-models/language_models_are_unsupervised_multitask_learners.pdf)
reports LAMBADA final-word accuracy and perplexity on several text corpora.
The [GPT-3 paper](https://arxiv.org/pdf/2005.14165) also uses multiple-choice
commonsense, science and comprehension tasks. Our local protocols are adaptations.

| Public split | Cases | Question |
|---|---:|---|
| ARC-Easy test | 2,376 | Elementary science |
| ARC-Challenge test | 1,172 | Harder science questions |
| OpenBookQA main test | 500 | Basic facts applied to questions without a supplied book |
| HellaSwag validation | 10,042 | Plausible continuation |
| BoolQ validation | 3,270 | Yes or no about a passage |
| WinoGrande XL validation | 1,267 | Referent of a blank in a sentence |
| LAMBADA OpenAI English test | 5,153 | Predict the last word |

The [additional sources](verbal.json) contribute analogies (64), proverbs (12),
metaphor (46), irony (19), logical deduction (300), riddles (16) and BrainTeaser
word puzzles (393). [Preparation](verbal.py) excludes multi-answer proverbs and
inconsistent labels. The supplied sentence-puzzle file duplicated the word-puzzle
file and is excluded. Interpret the small splits individually.

[Download receipts](sources.json) pin datasets and digests. Run fetch.py and
public_data.py first with spacy-direct and en_core_web_lg. Only the prompt and
candidate texts are formalized. The LAMBADA target is withheld. The other
tasks use the dataset candidate order and score each answer separately.
For WinoGrande the blank becomes [blank] and the candidates are the two nouns.
A shared suffix of complete segments fits every answer within 160 positions.
Missing readings and cases that cannot fit are excluded and counted. Unseen
symbols can map to the unknown action in wireVSS. Report this limitation.
The models have different internal losses. [choices.py](choices.py) minimizes
mean field cost, mean wire cosine distance or whole-reply cosine distance per
candidate. Ties split credit. The baseline is mean reciprocal option count.
A 2,000-resample paired item bootstrap gives descriptive 95% intervals for
12 minus 6 layers. Correlated items, multiple tests and seed variation limit
the interpretation. No official leaderboard result is implied.

[GPT-2 small](https://huggingface.co/openai-community/gpt2/tree/607a30d783dfa663caf39e06633721c8d4cfcd7e)
is a frozen local reference with 124,439,808 parameters. Run reference.sh
and gpt2_reference.py separately. It ranks candidate continuations by mean
BPE negative log likelihood. It has its native 1,024-position context.
LAMBADA uses a next-word request after the passage and a separate plain-prefix
check for GPT-2. Its teacher-forced greedy subtoken match is a prefix test.
It is stricter than guessing the first letter and does not test whether another
subtoken would extend the word. The VSA bots generate text normally.
No GPT weights, ratings or benchmark labels enter training or chat.

The 13 choice panels ran after training on the local GPU while dialogue review
was in progress. The queue reuses their completed results. A post-hoc analysis
in the [ledger](../../experiments.md) excludes items with at least one unknown
wireVSS action and scores all models, including the frozen GPT-2 reference,
on the same remaining indices. Scores on this subset have a different denominator.
LAMBADA free generation is a separate job.
