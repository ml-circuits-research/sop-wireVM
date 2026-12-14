# Overnight experiments · 14–15 December 2026

The main question is whether a visitor would want to keep talking to the chatbot.
The comparison covers three generators. No tools, retrieval, external text embeddings or
handwritten answer selection run inside them. A local judge only sees generated dialogue.
Training and test data, model weights, jobs and results have separate records below.

## Run ledger

| Run | Design and volume | Observations so far | Evidence |
|---|---|---|---|
| E26 | Change the earlier exchange, keep current request and labels fixed | Real history reached 60.53% on four-way context choice and 79/131 plausible replies. E18 scored 47.95% and 96/131. | [Protocol and results](experiments/e26_history/README.md) |
| E27 | Five topic modules, 13,965 conversations | Pass four matched both outcomes for 65/80 familiar frames and 3/80 reworded situations with rVSS. A strict frame match leaves other plausible replies unclassified. | [Breakdown](experiments/e27_topics/meaning.csv) |
| E28 | 153 modules, 1,094,661 examples, 99,397,898 logical wires per pass | wireVSS and pointVSA running on identical supervised positions. circuitVSS completed both passes and adaptation. | [Run plan](experiments/e28_scale/README.md) |
| E29 | Wikipedia, ConceptNet and conversational rehearsal. All three architectures at 6 and 12 layers | Verified all 5,788 batches of the matched training set. Queued after E28. | [Simple English counts](experiments/e29_facts/counts.json) |
| E30 | Twenty interactive scenarios per primary model, ten visitor and ten bot turns per session | Pending the final artifacts. | [Local evaluator](experiments/e30_review/local.py) |

In E28 the circuitVSS checkpoint at 8,631 updates matches E19 byte for byte.
The second pass reuses all 99,397,898 wires. It is excluded from the one-pass
comparison. The three predictors use the same source inventory. circuitVSS
has a different supervision unit, handles system messages as context and had
a different final conversation practice in E19. We will record this limitation
when comparing architectures. The E29 depth comparison matches examples within
each architecture. searchVSS was stopped on request at 28 shards and 709,029
pairs. It does not participate in the comparison or conversation review.

## Fixed questions for the morning

1. Do longer conversations stay coherent, keep track of who did what and adjust to corrections?
2. Does increasing the depth of each predictor improve free generation on the same source turns?
3. Does factual training raise specificity without making ordinary social replies more awkward?
4. Which failures originate in the reader, predicted circuits or decodeNL? Save user text, reader output, predicted wires and decoded sentences separately for diagnosis.

## Criteria

Keep the [24 automated diagnostics](experiments/e25_point/quality.py) separate from judgments.
They include repetition, topic words, diversity, question patterns, output length and syntax.
Use the same 512 SODA sessions with three replies each, 131 social turns, 100 memory cases
and 112 polarity cases. Report missing coverage explicitly. A reply can reuse the right
noun and still reverse the meaning. Exact wire reconstruction is a diagnostic.

| Question | Protocol |
|---|---|
| Does the reply make sense? Is it specific? | Score the two dimensions separately, following [Meena](https://arxiv.org/abs/2001.09977). An acceptable generic response can score well on sense. |
| Does the conversation hold together? | Assess continuity and flow across the full dialogue, inspired by [FED](https://aclanthology.org/2020.sigdial-1.28/). |
| Is there a contradiction? | Track earlier statements and later corrections as in [DECODE](https://aclanthology.org/2021.acl-long.134/). |
| Does the bot follow a checkable request? | Check explicit constraints separately from content following [IFEval](https://arxiv.org/abs/2311.07911). |
| Does the source support the claim? | Compare an individual claim with its article where evidence is available. Following [FActScore](https://aclanthology.org/2023.emnlp-main.741/), separate support from coverage. An absent claim is no evidence of accuracy. |
| Which conversation would a visitor continue? | Compare anonymous dialogues using the same scenarios, inspired by [ACUTE-Eval](https://arxiv.org/abs/1909.03087). |

These are local adaptations. No official benchmark score is claimed. One local model acting
in fresh contexts as visitor and reviewer can share biases across roles. Keep the full transcripts,
the first clear break and the explanation. Human review remains useful for disputed examples.

## Ideas to discuss, held out of the overnight plan

* Measure entity binding independently of lexical overlap. In E27 a neighbor returned a dog and the bot was glad the visitor found the neighbor.
* Check whether a high rate of obligatory subject mentions in practice makes the model insert a noun when a simple acknowledgment would suffice.
* Examine why better conditional scores can coexist with worse free dialogue. Count how often an early error persists into the next turn.
* Check whether poor recall is associated with losing the relevant turn to the context window.
* Compare manually judged and local-judge failures before using subjective scores for a release decision.

Live job logs are in the sibling directory external-data/wirevm/e28, e29 and e30.
No training grades, review dialogue or judge output enter optimization. No demo publication is planned overnight.

## Pre-registered depth comparison

The matrix below is fixed before the E29 optimizer starts. All three predictors
use the corresponding single-pass pretraining and adapted checkpoint. The
6-layer and 12-layer versions of each predictor see the same target and batch.
The added residual projections start at zero. On a CPU preflight with real
intermediate weights, all three pairs produced identical tested hidden states
or reply points immediately after expansion. [Preflight](experiments/e29_facts/preflight.py)
checks functional identity on test inputs, without comparing trained scores.

| Generator | 6 layers | 12 layers | Primary long-chat arm |
|---|---:|---:|---:|
| wireVSS | 12,900,672 | 23,547,456 | 12 |
| pointVSA | 12,431,744 | 23,078,528 | 12 |
| circuitVSS | 27,380,224 | 46,294,528 | 6 |

The primary arms are the closest available parameter sizes. All six go through
the 24 automated diagnostics, memory and tone tests, plus a 360-question
fact panel. The local interactive review covers only the three primary arms.
Depth is tested during continued learning. There is no 12-layer run from scratch
on the full pretraining corpus. The causal backbones, output losses, number of
turns retained and original training histories differ across architectures.
Their loss values cannot be ranked against each other.

| Added curriculum | Unique examples | Logical wires | Final reply wires |
|---|---:|---:|---:|
| Simple English Wikipedia | 58,050 | 790,488 | 395,496 |
| English Wikipedia | 47,994 | 641,559 | 380,118 |
| ConceptNet | 5,793 | 53,828 | 24,837 |
| Conversational rehearsal | 73,354 | 1,691,856 | 348,036 |
| Total per pass | 185,191 | 3,177,731 | 1,148,487 |

The [module receipts](experiments/e29_facts/sources.json) cover 25 knowledge
modules and six conversation modules. [Verification](experiments/e29_facts/verify.py)
loaded all 185,191 examples, checked 5,788 batches and counted 1,148,487 targets.
The invitation to ask for information in one follow-up is context only.
We drop whole old exchanges from rehearsal if they cannot fit the 88-position
input limit. In total 3,133 old exchanges were omitted from practice-continuity.
The literal inventory grows from 24,576 to 53,239 using training answers only.
The output codebook therefore also changes compared to E28.

The plan for each arm includes eight passes, 46,304 updates, 25,421,848 logical wire exposures
and 9,187,896 target wire exposures. The batch size is 32 with a final partial
batch. AdamW has learning rate 0.00012, weight decay 0.04, dropout 0.05 and
gradient clipping at 1. Training archives are saved after passes 1, 4 and 8.
An optimizer state is saved after every pass. Only the last pass goes to the
main comparison. No model is selected using the test grades.

## Local evaluator calibration

A deliberately flawed ten-turn example had the neighbor returning a lost dog,
followed by an eight-turn loop. The judge identified the first entity error on turn
two but described the loop as seven verbatim answers. Exact repetition counts
use code. This one example only validates the interface and illustrates a limitation.

<!-- measured-results -->

## Measured results

This section is generated by [report.py](experiments/e29_facts/report.py) from [recorded results](experiments/e29_facts/results.json). Missing rows are pending.

E28 paired pretraining completed 16/39 stages with 454,986 examples, 41,582,360 logical wires and 20,435,122 target wires per model. Last saved stage including adaptation was wave-16.

### Free generation

wire, point and circuit1 are the pre-curriculum controls. circuit2 separately repeats pretraining. A suffix of -8 indicates the final curriculum pass. The number before it is depth. The reference row uses corpus replies. Percentages are rounded.

On SODA, syntax checks decoded text and circuits together. Repeat counts a previously used full reply on 1,024 follow-ups. Detail counts a newly introduced rare input word in the answer on 896 eligible turns. It only measures word reuse. Top ten is a share of nonempty answers.

| SODA, n=1,536 | Syntax % | Repeat % | Sentence repeat % | Detail % | Question % | Top ten % | Empty % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| reference | — | 0.00 | 0.98 | 19.64 | 33.79 | 2.93 | 0.00 |
| circuit1 | 32.55 | 0.88 | 4.10 | 0.11 | 27.67 | 12.73 | 1.30 |

Social has 131 turns and 92 follow-ups. Recall requires the expected short answer. Only recognized replies count toward tone coverage. Conflicts are counted within coverage.

| Model | Social syntax % | Repeat % | Consecutive questions % | Recall /100 | Tone covered /112 | Tone conflicts |
| --- | --- | --- | --- | --- | --- | --- |
| circuit1 | 47.33 | 0.00 | 21.74 | 0 | 0 | 0 |
