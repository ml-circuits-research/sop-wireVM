# E18 · How often does the model ask a question?

We counted questions in the last practice pass and 131 free replies and changed the training targets for optional questions.<br>
The four social sources contain 146,565 assistant turns with 102 distinct normalized replies and only 33 distinct questions.<br>
Compare two runs from the same mixed weights on full conversation quality before changing the demo.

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
