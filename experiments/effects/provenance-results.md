# Learning which result a reply belongs to

An operation may return a new set of possible positions before the speaker answers. A value in the response may also appear in the previous table. Counting that overlap as an explanation of the previous question can train the model to offer information nobody requested.

[Pre-fit protocol](provenance.md) · [Original diagnostic](origins.json) · [Input audit](origin-check.json) · [All five fits](provenance-fit.json) · [Scores and intervals](provenance.json) · [Outcome ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/4e868aff/dataset/toolVSS/DISCOURSE.md#mention-links-and-position-changes)

## Intervention

Use the [linked architecture with source-preserving delivery](linked-results.md). Change the attribution in training and in disjoint demonstration profiles. If the system turn following a training question carries a new nonempty result, give the prior observation an empty disclosure target. The new result may come from the same service. No annotated actions, intents, source alignments or human preferences are required. Scored cases receive no hint that a new result will appear.

Of 49,531 training examples, 8,147 were followed by a new result. The number of nonempty targets fell from 14,101 to 12,635. No example was discarded. On the disjoint profile halves, 587/3,642 and 1,002/6,493 demonstration signals were isolated. The [independent audit](check_origin.py) checked the source results and the exclusion of all 3,897 and 6,529 scored turns. The new fits matched the initial weight hashes of the five original linked fits and used the same twelve passes, batch order, activation cutoff and decoder.

## Outcome

Each count is a mean over five fits. The 95% intervals on paired changes resample conversations. The test populations had been inspected previously. These are results on recorded service dialogues after a table has been supplied.

| Outcome | Development, prior → isolated | Change in percentage points | Test, prior → isolated | Change in percentage points |
|---|---:|---:|---:|---:|
| Unsolicited deliveries | 208.6 → 129.4 of 2,890 | −2.74 [−3.36, −2.17] | 349.0 → 281.4 of 4,866 | −1.39 [−1.80, −1.00] |
| Complete requested values through verified text | 708.4 → 710.4 of 1,007 | +0.20 [−0.54, 0.94] | 1,134.4 → 1,135.0 of 1,663 | +0.04 [−0.58, 0.67] |
| Partial or wrong deliveries | 141.6 → 135.6 | −0.60 [−1.37, 0.18] | 225.0 → 221.2 | −0.23 [−0.83, 0.38] |
| Complete on multiple requests | 255.6 → 256.4 of 412 | +0.19 [−0.67, 1.08] | 405.0 → 405.0 of 681 | 0.00 [−0.94, 0.95] |
| Complete on schemas absent from fitting | 217.8 → 216.4 of 397 | −0.35 [−1.67, 0.92] | 802.4 → 805.8 of 1,132 | +0.30 [−0.49, 1.09] |

All five fits in each population reduced unsolicited delivery. On turns with a subsequent result, the counts fell from 93.8 to 17.0 of 629 and from 101.2 to 23.0 of 1,001. On the rest they went from 114.8 to 112.4 and from 247.8 to 258.4. The improvement is concentrated where the attribution changed. These observations do not establish that the system can decide which operation to execute next. A mixed request may both concern the prior result and trigger a new one. This attribution rule would miss such a training signal.

## Artifact and decision

The [first-seed archive](../../models/toolVSS/provenance.npz) contains the projection and vocabulary in 624,540 bytes. It requires separate local demonstrations, a schema, a logged observation, the existing reader and decoder. The [one-at-a-time check](provenance-live.json) reproduced the frozen destination on all 10,426 turns and the delivery totals. In this particular fit, complete deliveries **fell** from 700 to 691 and 1,125 to 1,097. Unsolicited deliveries fell from 234 to 155 and 392 to 338. Keep the intervention for research. Choosing a checkpoint on these same outcomes would invalidate an independent evaluation. The default and demo stay unchanged.

## Reproduce

Start with the [paired linked runs](linked-results.md#reproduction), then run the following from the repository root. The last command replays one turn on the current machine. The archive can also be used without retraining with the same reader cache, observation archive and parent toolVSS package.

~~~bash
source experiments/effects/env.sh
python "$P/origins.py"
python "$P/check_origin.py"
CUDA_VISIBLE_DEVICES=0 python "$P/provenance.py" train
CUDA_VISIBLE_DEVICES=0 python "$P/provenance.py"
python "$P/score_provenance.py" --publish
python "$P/provenance_live.py" --build
python "$P/provenance_live.py" --split test --index 82
~~~

Index 82 is a selected illustration of a successful multiple request. The reader retrieves a phone number and whether a service is available. The realized answer consists of the number and the bare word “True.” The verified field set is correct. The user-facing phrasing still lacks a natural statement linking the property to the value.
