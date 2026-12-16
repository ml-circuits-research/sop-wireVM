# E17 · Matched comparisons and blind review

We tested six configurations on 131 social turns with model identities masked.<br>
After 99.4 million wires, direct wireVSS gave 77 plausible replies, the archived formula 78, learned searchVSS 78 and direct BPE 96.<br>
Stop scaling this one-pass curriculum for now. Compare shorter practice targets in [E18](../e18_topics/README.md) and whole replies in [E19](../e19_circuits/README.md).

## What was compared

The [matched-data audit](wave-10/matched.json) checks 283,247 examples from 40 modules,
including the same SODA train sources, then the same 189,513 mixed and 73,354 focused
exercises with ordered ID digests. The checkpoint-10 predictor saw 25,795,125 wires before
practice. The BPE model has 12,900,480 parameters and wireVSS has 12,900,672.
Both have six layers of width 384. BPE uses 5,355 byte-level codes and 512 positions.
Each direct run explores a single path, with repetition guards and up to four sentences.
The context units, output caps, losses and number of updates differ. This matches
example exposure and direct search width. Compute budgets differ. An [E19 role audit](../e19_circuits/verify.py)
found that wireVSS also scored the 291 SmolTalk system turns (4,324 wires) as
targets, while BPE used those messages only as context.

| Reader | Response mode | Natural | Generic but plausible | Odd | Sessions without odd replies |
|---|---|---:|---:|---:|---:|
| rVSS | wireVSS | 40 | 30 | 61 | 1/32 |
| rVSS | E16 formula | 44 | 31 | 56 | 4/32 |
| rVSS | searchVSS | 44 | 35 | 52 | 2/32 |
| spaCy-direct | wireVSS | 37 | 36 | 58 | 2/32 |
| spaCy-direct | searchVSS | 43 | 34 | 54 | 2/32 |
| Text | BPE | 67 | 24 | 40 | 9/32 |

[Results and paired intervals](wave-10/comparison.json) use one assistant reviewer, who had
seen some earlier control outputs. The scripts randomize model order per conversation and
collapse identical histories, yielding [542 distinct ratings](wave-10/blind.csv) for 786
turns. A generic follow-up can pass. Contradictions, unrelated replies, conspicuous loops and
unintelligible text fail. The whole-session count excludes four sessions containing other tasks.
BPE gained 16.03 points over direct wireVSS (paired session bootstrap 95% interval 8.66 to
24.06). Search gained 6.87 points over direct wireVSS (−2.26 to 16.54) and 3.05 over the
formula (−5.56 to 11.67). The two reader differences were +2.29 and −1.53 points for
spaCy-direct. Small effects remain uncertain. These exploratory intervals describe one
panel and one training seed. No rating enters the training data.

## Does the reply follow the subject?

A [secondary masked review](wave-10/topic.json) isolates 77 turns describing an experience,
activity or feeling. The subset and the 15 reversals or changes of plan are documented in
[topic.py](topic.py). This was an exploratory analysis added after the first review.
An already implausible reply fails. A detail explicitly connects to something the user said,
including paraphrases such as pet for kitten. A situation response picks up an emotion or
asks a fitting follow-up without using a specific detail. Generic offers to listen get
no topical credit. A positive reaction to a recovery can count on its own. It cannot prove
that the model used previous turns.

| Mode | Specific detail | Situation only | Generic | Odd | Followed a change, including tone |
|---|---:|---:|---:|---:|---:|
| wireVSS | 0 | 27 | 6 | 44 | 2/15 |
| E16 formula | 1 | 29 | 8 | 39 | 5/15 |
| searchVSS | 2 | 30 | 9 | 36 | 5/15 |
| BPE | 6 | 36 | 4 | 31 | 5/15 |

[Reviewing all 305 candidates](wave-10/alternatives.json) on the actual searchVSS trajectories,
56 of 77 turns offered a situational or specific response. Search chose one in 32 cases.
Only six turns offered any suitable detail and two were chosen. Of 15 changes, 11 had an
appropriate option and five were selected. The rejected options were shuffled and scored
separately. Their rejected status was known. These bounds hold locally on the recorded
histories. Changing a reply could alter all later candidates.

## Models and context

In [Settings](https://ml-circuits-research.github.io/nlu-demo/settings.html) choose direct
wireVSS or searchVSS. Both use the [same portable ZIP](../../models/chat-e17-10.zip).
The optional [selector](../../models/search-e17.bin.gz) is a single 1,696,769-parameter model.
It scores up to four valid distinct replies using VSA history and candidate projections, the
signed first-choice margin, repetition and completion. The original path can suppress branching
on copy. [Training](selector.json) used 820,401 SODA positives across 223,430 dialogues,
negatives within each conversation, unrelated conversations and 3,959 distinct-from-target
generated negatives. Eight passes used no human scores or association lists. Python and JS
quantized scores differed by at most 0.000000775 across [64 comparisons](selector-parity.json).
The old [manual formula](../e16_transfer/heuristic.mjs) is confined to experiments.
Historical files labelled learned or rerank use earlier E16 scoring variants. The E17 model
is labelled selector.

A [local stress test](history.json) fed 300 successive messages without resetting the direct
model, cycling through the social prompts. It generated 300 answers and shortened context
264 times. The median was four previous exchanges and the observed maximum was five.
There are 160 positions with 72 reserved for generation. The 88 remaining positions include
current input, role markers and the retained complete exchanges. These counts measure capacity.

## Reproduction

Use the [Spark environment](../../spark/README.md) with the [E16 checkpoint and batches](../e16_transfer/README.md).
From the repository root run the relevant commands below. The long-running scripts wait for
source manifests and checkpoints. Run the input builders before resuming the full pretraining run.
The [cache check](cache-parity.json) compares tensors for 192 windows under both batch sizes.
Checkpoint 22 used batches of 20. The continuation requests 48, a confound in volume comparisons.

```sh
J=experiments/e17_review
CUDA_VISIBLE_DEVICES="" python "$J/points.py"
CUDA_VISIBLE_DEVICES="" python "$J/cache_test.py"
bash "$J/resume.sh"
CUDA_VISIBLE_DEVICES="" python "$J/bpe_data.py"
CUDA_VISIBLE_DEVICES="" python "$J/practice.py"
python "$J/bpe.py" 10
python "$J/bpe_adapt.py" 10
python "$J/bpe_chat.py" 10
python "$J/matched.py" 10
bash "$J/bpe-run.sh"
WIREVM_READER=spacy-direct python "$J/panels.py"
bash "$J/control.sh" 10
CUDA_VISIBLE_DEVICES="" bash "$J/negative.sh"
bash "$J/rank-data.sh"
python "$J/selector.py"
bash "$J/selector.sh"
node "$J/history.mjs"
for report in ab topic options; do python "$J/$report.py" report 10; done
```

For a fresh masked review, use a separate checkout and rating files. Run
`ab.py prepare 10`, then `ab.py show 10 0 4` and `ab.py rate 10 0 4 '…'` with one
space-separated block per conversation (n natural, g generic, x odd), continuing across
36 sessions. The local masking seed and the form key are stored outside Git.
The [rebuild check](rebuild.json) reproduced all 126 parts of one SODA shard byte for byte.
See [read times](io.json) for the local CSV and compressed input comparison.

## Independent ratings

[Download the 30-response offline questionnaire](review-30.html) and open the file in a browser.
Only the last response is rated. Save the CSV locally. Model identities and the random key are kept
separate. These are human test judgments. They are excluded from training.

The [frozen test](holdout.csv) contains 20 four-turn conversations. Check it with
`sha256sum -c holdout.sha256` from this directory before running the final comparison.
The 131 social turns in E13–E16 remain a separate development panel.

## Paired history probe

[Sixteen pairs](context/pairs.csv) keep the final message and its rVSS circuits fixed.
Change the previous exchange from a welcome to an unwelcome situation, allowing the
assistant to answer freely, then repeat the last message with empty history.
[Labels](context/tone.csv) assign an explicit positive reaction, negative reaction or other
to each distinct answer in shuffled order with no model or condition shown.
A neutral clarification can be appropriate and still miss this deliberately narrow test.
Earlier exchanges include generated responses, so this measures the whole interaction.

| Mode | Changed wording | Changed tone category | Both directions expected | Expected sides with history | Expected sides empty |
|---|---:|---:|---:|---:|---:|
| wireVSS | 8/16 | 2/16 | 0/16 | 3/32 | 4/32 |
| searchVSS | 12/16 | 7/16 | 1/16 | 8/32 | 9/32 |
| BPE | 7/16 | 6/16 | 1/16 | 8/32 | 7/32 |

Generate [the report](wave-10/context.json) from the repository root.

```sh
J=experiments/e17_review
node "$J/context.mjs"
bash "$J/context.sh" 10
python "$J/context.py" bpe 10
python "$J/context.py" report 10
```

## Demo revision E17b

The [demo](https://ml-circuits-research.github.io/nlu-demo/?v=e17b) enables a retry if the
first sentence copies a single word identical to the previous opening after the input changes.
The retry sees only the current message. The prior exchanges are retained for subsequent turns.
The original candidate remains if generation fails or its opening is unchanged.
The transcript marks accepted retries. This can discard relevant context for one reply.
The checkpoint and selector weights are unchanged. All tables above refer to E17 without
this extra guard. The [100 recall checks](wave-10/recall-guard.json) gave identical answers
with and without it, including 91 correct. These checks cannot rule out all false positives.

```sh
node experiments/e14_pairs/recall.mjs models/chat-e17-10.zip experiments/e17_review/wave-10/recall-guard.json --copy-guard
cmp experiments/e16_transfer/wave-10/focused/recall.json experiments/e17_review/wave-10/recall-guard.json
```

## Matched midpoint

The [midpoint](wave-22/matched.json) covers 629,213 examples in 88 modules and
57,353,296 input and response wires. The two adaptation passes repeat the procedure above.
[Masked judgments](wave-22/comparison.json) carry over 80 of 533 exact full histories,
and the remainder were graded in a new randomized order. Each condition uses rVSS
unless a different input reader is stated.

| Mode | Plausible / 131 | Clean / 32 | Situation or detail / 77 | Detail / 77 |
|---|---:|---:|---:|---:|
| wireVSS | 79 | 4 | 40 | 1 |
| E16 formula | 79 | 6 | 40 | 2 |
| searchVSS | 79 | 5 | 35 | 0 |
| spaCy-direct wireVSS | 81 | 5 | 38 | 2 |
| spaCy-direct searchVSS | 83 | 7 | 35 | 0 |
| BPE | 97 | 10 | 47 | 4 |

The [change in direct wireVSS](wave-22/vs-10.json) is +6.87 points with paired session
bootstrap interval −1.59 to 15.57. The searchVSS change is zero. [Specific uptake](wave-22/topic.json)
remains rare. In the [same last message test](wave-22/context.json) the models matched
both tone directions on 0, 0 and 2 pairs out of 16 for direct wireVSS, searchVSS and BPE.
Use the midpoint for diagnosis and continue the matched full run. The [question experiment](../e18_topics/README.md)
tests a separate change to the focused targets.

```sh
J=experiments/e17_review
bash "$J/midpoint.sh"
python "$J/bpe_adapt.py" 22
python "$J/bpe_chat.py" 22
bash "$J/context.sh" 22
python "$J/context.py" bpe 22
python "$J/context.py" report 22
python "$J/ab.py" report 22
python "$J/topic.py" report 22
python "$J/transfer.py" 10 22
```


## Final pretraining endpoint

[The matched data check](wave-39/matched.json) verified 153 source modules and 1,094,661
complete training examples. WireVSS used 50,861 updates and BPE 41,494 before adaptation.
Both saw the same 189,513 mixed and 73,354 focused examples. Batch size increased from
20 to 48 after checkpoint 22 for the rest of the base pass. The comparison cannot
attribute changes to data volume alone.

| Configuration | Plausible / 131 | Natural | Clean / 32 | Situation or detail / 77 | Detail / 77 | Change of situation / 15 |
|---|---:|---:|---:|---:|---:|---:|
| rVSS direct | 77 | 48 | 4 | 32 | 0 | 6 |
| rVSS archived formula | 78 | 56 | 7 | 37 | 0 | 7 |
| rVSS learned selector | 78 | 47 | 6 | 33 | 1 | 7 |
| spaCy-direct direct | 77 | 49 | 3 | 29 | 1 | 5 |
| spaCy-direct learned selector | 75 | 46 | 4 | 34 | 1 | 6 |
| BPE direct | 96 | 74 | 6 | 42 | 5 | 7 |

[Masked grading](wave-39/comparison.json) used 523 distinct conversation histories,
137 with identical previously rated histories. One assistant reviewer graded the rest.
Direct wireVSS gained 5.34 percentage points [over checkpoint 10](wave-39/vs-10.json)
with a paired session bootstrap interval of −3.17 to +13.64. Its change [since
checkpoint 22](wave-39/vs-22.json) was −1.53 points (−9.60 to +5.67). The learned
selector gained 20 turns and lost 19 against direct generation. BPE led direct wireVSS
by 14.50 points (+4.65 to +25.21). Changing the reader gave no clear gain.
[Topic scores](wave-39/topic.json) count a fitting emotional response as linked even
when generic. [Context probes](wave-39/context.json) recovered both desired tones for
0/16 pairs with direct wireVSS, 0/16 with learned search and 1/16 with BPE. Better
continuation likelihood did not reliably predict better free conversation here.

```sh
J=experiments/e17_review
python "$J/matched.py" 39
python "$J/context.py" report 39
python "$J/ab.py" report 39
python "$J/topic.py" report 39
python "$J/transfer.py" 10 39
python "$J/transfer.py" 22 39
```
