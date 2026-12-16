# E21 · Does matching the selector to the generator improve chat?

We continued the E17 selector on the conversational data used by E18 while leaving the generator unchanged.<br>
The masked comparison found 90/131 plausible turns versus 84 for the original selector and 96 for direct wireVSS.<br>
Keep the public selector unchanged. The gain is uncertain and the new selector misses changes of situation more often.

[Training](refine.py) starts from the shipped E17 INT8 network, which learned from SODA and
same-conversation, other-conversation and model-generated negatives. The scalar head remains
frozen. Only the two VSA projections are updated. In each batch the target is the matching
response among distinct responses, with exact duplicate vectors combined. This avoids penalizing
an identical response appearing in several dialogues. Distinct responses can still be equally
acceptable. The [training record](selector.json) covers 293,885 pairs, 100,078 distinct target
vectors, four passes and 1,696,769 total parameters. No ratings or user logs enter training.

The [INT8 parity test](parity.json) compares 64 scores in Python and JavaScript. The largest
absolute difference is below 0.000001. [Evaluation](eval.sh) uses the same four-path limit,
rVSS readings, generation settings and scripts as E18. The coding assistant evaluated the
anonymous randomized panel. A previous rating carries over only for the same full history.

| Mode | Natural | Generic | Odd | Clean sessions / 32 | Situation or detail / 77 | Updates / 15 |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 52 | 44 | 35 | 12 | 37 | 8 |
| E17 selector | 54 | 30 | 47 | 5 | 40 | 8 |
| Adapted selector | 51 | 39 | 41 | 6 | 38 | 5 |

The [paired estimate](wave-1/comparison.json) is +4.58 percentage points for the new selector
over E17, with a 95% session bootstrap interval from −2.27 to +12.20. The [topic review](wave-1/topic.json)
shows zero specific details for the adapted selector. The learned score still depends on what
the generator proposes. The compact experimental archive stays in external storage.

```sh
O=experiments/e21_selection
python "$O/refine.py"
bash "$O/eval.sh"
python "$O/masked.py" prepare 1
python "$O/masked.py" report 1
python "$O/masked.py" topic-report 1
```
