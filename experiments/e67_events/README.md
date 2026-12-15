# E67 · Follow-up questions from SODA

We tested whether a question from a similar event could replace a generic reaction without repeating the event verb.<br>
Sixteen replies gained a different evidence-backed question in 1,992 turns. Several questions changed the meaning of the event.<br>
Keep E66 for local review and test [predicate and argument constraints](../e68_roles/README.md) before using this table.

## Training

[Protocol](protocol.md) · [Original questions](baseline.csv) · [Baseline counts](baseline.json) · [Survey](survey.json) · [Selection](mining.json) · [Exposure counts](background.json) · [Reader checks](surfaces.json) · [Fit](fit.json)

The baseline asked 246 questions in 500 conversations. Surprise accounted for 108, clarification for 73 and event questions for 24. We inspected all event questions and the 16 missing-referent questions. Some asked for information already provided.

The source is the training split of SODA modules 0–119. We surveyed 4,865,834 three-turn sequences with speakers A, B, A. In 645,833 the first message ended in an eligible statement and B asked a qualifying question. For 531,967 the third message began with a declarative sentence and included a fresh verb, head or modifier of at least four letters. This is a weak proxy. The new word can occur later or be unrelated to the question.

We retained questions occurring at least 15 times, checked for a supported event and a compatible requested detail, and found 27,063 observations before the final support filters. Of 212 candidate questions, 211 passed rVSS, decodeNL and the independent syntax check. One changed during realization. The final table uses 154 of the [verified forms](forms.csv). The [22,315 rows of evidence](https://github.com/ml-circuits-research/sop-llm-dataset/tree/cb438c1d6e31ee83fd30bc04447b9df68d0b21b0/dataset/toolVSS/soda-continuations-v1) represent 10,723 different turns from 10,635 conversations. Multiple cues can describe one turn. [SODA attribution and license](https://github.com/ml-circuits-research/sop-llm-dataset/blob/cb438c1d6e31ee83fd30bc04447b9df68d0b21b0/README.md).

The [table](table.json) holds 1,003 cue and question pairs under 727 cues. Each requires four distinct prompts and four conversations. The score uses the smaller of the two counts and a Wilson lower bound. Exposure includes eligible turns followed by other replies. See the [estimator](fit_events.py) for the frequency and lift filters. The [tool](../../wirevm/tools/event_questions.py) proposes one eligible SODA question. The [grammar vocabulary](../../worlds/dialogue/event-questions.csv) and insertion at the first eligible generic action are manual choices. The E66 action weights are frozen. Neither the reference reply nor its continuation is available during inference.

## Results

[Paired results](paired.json) · [All SODA changes](soda-changes.csv) · [Script changes](scripts-changes.csv) · [Long replay](long-changes.csv) · [20 blinded scripts](review-20.md) · [Script key](review-key.csv)

| Measure | E66 | E67 proposals only | E67 with filled-slot checks |
|---|---:|---:|---:|
| Questions in 1,992 replay turns | 246 | 247 | 246 |
| New question action selected | 0 | 18 | 18 |
| Changed action or text | 0 | 24 | 35 |
| Distinct texts | 60 | 71 | 71 |
| Repeats in a session | 12 | 12 | 12 |
| Empty replies | 0 | 0 | 0 |
| Questions in 160 script turns | 36 | 41 | 41 |
| Questions in 200 long replay turns | 18 | 19 | 19 |

Two of the 18 questions reproduced the previous text. [Counting only changes in text](../e68_roles/paired.json) gives 16 new follow-ups and 33 changes overall. The full variant retained 21/21 restrictions, 5/6 contrasts, 8/9 persona checks, 99/100 catalog cases and [500/500 controlled memory sessions](../e55_session/toolVSS-e67-full.json). It passed the numerical replay criteria. However, offering to walk someone to a car elicited “What type of car are you looking for?” The [rVSS probes](../e68_roles/probes.csv) also show a search question about looking at the moon and a singular pronoun after two books.

[Transfer counts](transfer.json) and [first of 20 result files](held-00.csv) cover 1,264,254 adjacent pairs in modules 120–144. There were 19,058 eligible proposals and 12,148 selections in isolated sessions, or 0.96% of pairs. The proposed question appeared verbatim in the actual reply 901 times. Uniform reassignment to another selected input from a different conversation gives an expectation of 68.72. Among 8,741 selected inputs absent from the 4,617,225 normalized training prompts, 472 matched versus 27.73 expected. The comparison conditions on selection. It measures literal agreement and gives no correctness label for the remaining replies. The held modules have been inspected in earlier experiments.

## Reproduction

The [archives](models.json) can be rebuilt from Git without the training corpus. Full mining also requires the E66 replay inputs, the sibling dataset checkout, WordNet and soplang-nlu. Run on Linux from the repository root. The intermediate survey and held readings remain under external-data.

```bash
python -m experiments.e67_events.assemble_events
export SOPLANG_NLU_ROOT=../soplang-nlu
export SOP_LLM_DATASET=../sop-llm-dataset
export E67_WORK=../external-data/wirevm/e67
export PYTHONPATH=.:experiments/e65_choice:experiments/e64_questions:experiments/e63_support:experiments/e62_context:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue:experiments/e66_reactions:experiments/e67_events
D=experiments/e67_events
for stage in audit_baseline triples mine_events background surfaces fit_events; do
  python "$D/$stage.py" || exit 1
done
python -m experiments.e67_events.assemble_events
python "$D/census.py"
python "$D/paired_events.py"
python experiments/e55_session/audit.py "$E67_WORK/toolVSS-e67-full.zip"
```
