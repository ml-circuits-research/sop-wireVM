# E18 · How often does the model ask a question?

We counted questions in the last practice pass and 131 free replies and changed the training targets for optional questions.<br>
In the [masked comparison](wave-22/comparison.json) direct wireVSS rose from 74 to 96 plausible turns and from 4 to 12 clean sessions out of 32.<br>
Keep the shorter practice variant for further tests. Only two of 77 topical replies refer to a specific detail.

[Training counts](training.json) use full turns and normalized sentences with a question mark.
We lowercase and remove punctuation for counting distinct strings. Counts are taken after
exclusions used to build the E16 training batches. The four social sources exclude value and
recall practice. For the training variants all six sources are present. The 116,159
selected SODA pairs appear only in the earlier mixed pass. These have 87,839 distinct
normalized responses, including 35,939 distinct question forms.

[Brief practice](brief.py) keeps whole speech acts. For an assistant turn with a
non-question opening and a final question, we retain the question on approximately
half of such occasions and one in ten after a question. A hash of the item identifier
and turn determines inclusion. A question that is the whole reply is always retained.
This changes the relative frequency of the end-of-turn target after a complete sentence.
The change is applied only during training. No output text is cut during inference.
All remaining circuits are from the original CSV. The [batch report](brief.json) records
how the question-bearing targets dropped from 72,959 to 34,877 out of 192,379 assistant turns.
A later user message may implicitly answer a question removed from the preceding turn.
This is one possible downside of the experiment.

Both variants restart from the same quantized mixed checkpoint with seed 37 and a fresh
optimizer. They use 73,354 examples and 3,670 updates apiece. Training wire counts,
length-based batch order and donor prefix selection may change. The original focused
checkpoint used the uninterrupted optimizer and is an additional comparison only.
The same frozen [E17 selector](../e17_review/selector.json) ranks up to four paths.
No user transcript or evaluation rating is used in training.

```sh
K=experiments/e18_topics
python "$K/questions.py" train
python "$K/questions.py" 10
CUDA_VISIBLE_DEVICES="" python "$K/brief.py"
bash "$K/run.sh" 22
python experiments/e17_review/ab.py --brief report 22
python experiments/e17_review/topic.py --brief report 22
```

Use the [E17 masked review procedure](../e17_review/README.md) with the additional
`--brief` flag to grade new transcripts. Include all earlier turns in judging the reply.
Question counts alone give no credit for a generic response on an unrelated subject.

## Matched restart at checkpoint 22

| Mode | Questions / 131 | Consecutive questions / 92 | Natural | Generic | Odd | Clean / 32 | On situation or detail / 77 | Detail / 77 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original practice, direct | 87 | 44 | 40 | 34 | 57 | 4 | 35 | 2 |
| Shorter practice, direct | 32 | 4 | 52 | 44 | 35 | 12 | 37 | 2 |
| Original practice, learned search | 81 | 36 | 40 | 37 | 54 | 3 | 40 | 0 |
| Shorter practice, learned search | 30 | 3 | 54 | 30 | 47 | 5 | 40 | 1 |

The [question counts](questions-22.json), [ratings](wave-22/blind.csv) and
[topic review](wave-22/topic.json) use the same free conversations with rVSS.
Each model receives its own previous answers. One assistant reviewer graded 479 distinct
histories, including earlier grades for exact history matches. The reviewer had seen some
model outputs. This is a development panel. No human preference score is implied.
The direct variant gained 28 replies and lost 6, a net +16.79 percentage points
(95% paired session bootstrap +10.07 to +23.70). With search the interval spans zero.
Of the 22 additional plausible replies, 10 are accounted for by the increase in generic
replies. Shorter answers leave fewer chances for an unrelated follow-up.

The four social sources have 146,565 assistant turns, 102 distinct normalized replies and
33 distinct questions. In [an overlap audit](overlap.json) run with
`python experiments/e18_topics/overlap.py`, a response repeats a literal from the latest
user turn outside the 250 most frequent vocabulary entries in 5,293 of 146,565 social
turns and 17,672 of 116,159 selected SODA pairs. The audit counts alphabetic literals with
exact case and excludes frequent entries case-insensitively. Reuse is only a diagnostic.

## Repeat at checkpoint 39

After the full base pass, [the matched restart](wave-39/comparison.json) improved direct
generation from 77 to 87 plausible replies and from 4 to 11 clean sessions. The change
was +7.63 percentage points (paired interval −0.85 to +17.12). The learned selector
rose from 71 to 86 plausible replies and stayed at 3 clean sessions. Direct questions
fell from 81 to 39, with 41 to 9 consecutive pairs. [Topicality](wave-39/topic.json)
stayed at 30 of 77 for the direct runs, including one detail in each. [Value recall](wave-39/recall.json)
was 92/100 compared with [90/100](wave-22/recall.json) for shorter practice at checkpoint
22. These value exercises use the saved spaCy-direct readings.

Choose the [checkpoint-22 shorter model](../../models/chat-e18-22.zip) for a browser trial
based on its 96 plausible turns and 12 clean sessions. Keep direct wireVSS as the candidate
mode. The 39 checkpoints count groups of training modules within one base pass.
The final model did not outperform the midpoint on this development panel.

```sh
K=experiments/e18_topics
bash "$K/run.sh" 39
for wave in 22 39; do
  node experiments/e14_pairs/recall.mjs "../external-data/wirevm/models/e18/wave-$wave/brief/browser.zip" "$K/wave-$wave/recall.json"
done
python experiments/e17_review/ab.py --brief report 39
python experiments/e17_review/topic.py --brief report 39
bash "$K/held.sh"
python "$K/held.py" report
```

## Confirmation on the reserved panel

The candidate was fixed at direct wireVSS with the shorter checkpoint-22 practice
before opening the [reserved 20 chats](../e17_review/holdout.csv). We verified the
original SHA-256 and ran all 80 user turns once per configuration. The wire modes
use identical rVSS readings with browser spelling, the same decodeNL and the
same E17b duplicate guard. Each configuration sees its own prior replies.
The BPE control is the focused checkpoint 39. The test is now consumed.

| Mode | Natural | Generic | Odd | Plausible / 80 | Clean / 20 | Questions |
|---|---:|---:|---:|---:|---:|---:|
| E17b direct | 21 | 10 | 49 | 31 | 0 | 49 |
| E17b search | 19 | 16 | 45 | 35 | 1 | 48 |
| E18 direct | 25 | 27 | 28 | 52 | 5 | 20 |
| E18 search | 23 | 22 | 35 | 45 | 2 | 21 |
| BPE | 29 | 28 | 23 | 57 | 3 | — |

One assistant reviewer rated [373 distinct complete histories](held/blind.csv)
with a hidden, randomly ordered mapping per conversation. [Paired results](held/comparison.json)
give a +26.25 percentage point gain over E17b direct (95% session bootstrap +12.5 to +40).
Most of the improvement came from more generic but acceptable replies. All 320 wire
replies passed the native syntax check. Even the strongest wire configuration still
had 28 odd replies. The BPE difference is inconclusive on this sample.

To inspect or independently grade the five arms, use `python "$K/held.py" show 0 4`
and `python "$K/held.py" rate 0 4 '...'` with one string per session, after moving
the existing ratings aside in a separate checkout. Use n, g and x for natural,
generic but plausible and odd. Repeat for the remaining four groups of sessions.
The masked packet is regenerated from the outputs with `python "$K/held.py" prepare`.
No human review was used to fit this model.
