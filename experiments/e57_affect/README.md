We measured whether evidence in the last contrast clause changes the selected social action.<br>
E57 followed both directions on 12/32 pairs versus 0/32 for E56. On the visible conversation diagnostic it improved from 1/6 to 3/6.<br>
Keep this as a limited improvement. Repeat handling, role errors and broader conversational relevance remain open.

# E57 · End-of-message tone

[Protocol](protocol.md) · [E56](toolVSS-e56.json) · [E57](toolVSS-e57.json) · [All controlled replies](toolVSS-e57.csv)

| Measure | E56 | E57 |
|---|---:|---:|
| Final tone in synthetic contrasts | 6/64 | 40/64 |
| Both directions per pair | 0/32 | 12/32 |
| Direct mood, coarse reaction family | 20/40 | 30/40 |
| Avoiding a polar response outside direct scope | 37/48 | 37/48 |
| Contrast in 20 prior development scripts | 1/6 | 3/6 |
| Repeated response in those scripts | 7/160 | 7/160 |
| Empty responses | 0/160 | 0/160 |

The 32 controlled pairs reuse eight adjectives, so successes are highly correlated. The coarse tone metric groups multiple social actions. The E56 regression file also reports a different, stricter action-label measure. No polar mood is licensed by the new tool on any of the 48 scope controls, but the underlying router still makes 11 polar choices. Choosing a neutral action does not by itself demonstrate understanding.

[Count sources](counts.json) are 43,410 training comments from the [pinned GoEmotions data](../e48_reasoning/goemotions.json) and 343,933 response-matched SODA observations from modules 0–119. The SODA count uses only the last user sentence with a declarative and without explicit negation. The 60 configurations compare prior smoothing, optional SODA evidence and the cutoff for a word with a clear sign. On GoEmotions development data the best macro F1 of 0.648 used **zero** SODA weight. Held-out comment classification reached 0.664. This lexical diagnostic uses the strongest token of a comment. The chat policy has stricter scope.

[Runtime](../../wirevm/tools/appraisal.py) follows the final coordinated clause of a contrast and checks the subject, negation and available modifier or verb. Only a unique lexical cue without a competing structured context can change the top action. The relation between tone and response comes from [80 observed labels](response-votes.json) from E48's controlled mood training data. A fixed preference for their majority action given a cue is a design decision. It can overrule more relevant dialogue context. This is a constrained router with explicit evidence, not an independent language model.

Use the E56 environment and local checkout. The [3,249-byte supplement](affect.npz) contains the sign, source counts, terms and two selected actions. No comment text is distributed. Reassemble from the checked E56 base, verify the ZIP digest and reproduce the measurements with

```bash
export PYTHONPATH=.:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E57_WORK=../external-data/wirevm/e57
python experiments/e57_affect/assemble.py
python experiments/e57_affect/measure.py models/toolVSS-e56.zip "$E57_WORK/toolVSS-e57.zip"
```

For raw reconstruction, the previous E51 caches and the pinned GoEmotions splits are required by collect.py. Run collect.py, then estimate.py. No neural fit or new LLM labels are involved. The public browser demo remains unchanged.
