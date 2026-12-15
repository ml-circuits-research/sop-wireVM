We fitted response polarity on 42,663 readable comments and calibrated 476 settings on development data.<br>
Matching signs rose from 509 to 814 and opposites fell from 116 to 42. The SODA replay used fewer distinct replies.<br>
Keep E62 as a local candidate. General dialogue still fails on relevance, intent and one script contrast.

# E62 · Turn-level evidence

[Protocol](protocol.md) · [Estimator](learn_tone.py) · [Tool-side observation](../../wirevm/tools/context_tone.py)

[20 blind script pairs against E60](review-20.md) · [Tone](toolVSS-e62.json) · [Intent and catalog](toolVSS-e62-results.json) · [Memory](../e55_session/toolVSS-e62.json) · [Trace](toolVSS-e62-panel.csv)

## Result

| Check | E60 | E62 |
|---|---:|---:|
| Same sign in 2,933 polarized comments | 509 | 814 |
| Opposite sign | 116 | 42 |
| Positive reaction to negative comment | 112 | 17 |
| Negative reaction to positive comment | 4 | 25 |
| Outside the two reaction groups | 2,308 | 2,077 |
| Polar reaction on 2,494 remaining comments | 523 | 260 |
| Both directions of a controlled contrast | 10/32 | 32/32 |
| Correct contrast in mixed scripts | 3/6 | 5/6 |
| Questions in mixed scripts | 19/160 | 36/160 |
| Correct direct actions on CLINC | 194/225 | 193/225 |
| False activations on other requests | 127/5,251 | 140/5,251 |
| SODA unique replies | 63 | 51 |
| SODA repeated replies | 7 | 10 |
| SODA questions | 220/1,992 | 233/1,992 |

The overall reduction in opposite reactions masks a deterioration in the other direction. Strong sympathy for positive comments is now more frequent. The CLINC ceiling used the original E58 reference (109 unrelated activations). E62 still meets the maximum one-point increase. In the 160 scripted turns it retained 8/9 answers about the assistant, 20/20 closings, 13/13 no-question and 8/8 lexical no-advice checks, with no empty replies. The controlled memory audit passed 500/500 and the catalog remained at 99/100. The 32 contrast pairs have just eight distinct adjectives. They give little evidence of open conversation quality. In a separate diagnostic, “My wife is helping me.” elicited “You're welcome.” The neighbors for the request detector were examples of thanks for help. That model can still miss who is doing the action.

## Local trial

The [small supplement](context.npz) stores 388 terms, evidence counts, strengths and action groups. Combine it with the committed E60 ZIP using NumPy. Rebuilding produced the same [SHA-256](fit.json) as the evaluated 5,854,318-byte archive. Chat needs a configured rVSS reader.

```bash
python experiments/e62_context/assemble_context.py ../external-data/wirevm/e62/toolVSS-e62.zip
python -m wirevm.converse --strategy toolVSS --models ../external-data/wirevm/e62/toolVSS-e62.zip --explain --ask "I was excited at first, but now I'm miserable."
```

## Interpretation

[Input fingerprints](comments.json) · [Aggregate frequencies](https://github.com/ml-circuits-research/sop-llm-dataset/tree/92cf642dc3932ed74d3ffcf12de5da02513b6d3d/dataset/toolVSS/comment-counts-e62-v1) · [All validation settings](validation.csv)

The model estimates document frequencies on the [GoEmotions](https://github.com/google-research/google-research/tree/7951440944924ac61b6e2f9a2a3c715834005c40/goemotions) training split, using rVSS circuit values. We exclude training texts whose normalized form occurs in development, test or earlier dialogue scripts. Repeated terms count once per comment. No prompt or response text is in the learned table. A lexical rating comes from [VADER](https://github.com/cjhutto/vaderSentiment/tree/44fc044cd877310ee8278a0eadf34bcd50d41d06), [MIT license](../e61_tone/VADER-LICENSE.txt).

The signed estimate combines a smoothed positive versus negative log ratio with a lexical rating. The tool records the source sentence and supporting word, its counts, lexical rating and a clause reference for explicit speaker states. We check the scope of questions, negation and uncertain statements. When the reader links a contrast, evidence from the earlier predicate cannot override the last direct assertion. In the absence of a direct signal we consider compatible evidence across the turn. Conflicting signs are treated as inconclusive. The additional CLINC detector sees only the last sentence and defers on contrasts. These are explicit tool rules. The sentiment estimates, supported response families and action scores come from data.

The human labels describe the original authors. Their sign is an imperfect proxy for an appropriate reaction. GoEmotions test comments were previously used for development benchmarks. The paired scripts are visible, fixed prompts. Neither comparison tests whether a live speaker would keep talking.

## Reproduction

The full audit uses the E60 reader environment, the pinned CLINC data, the E58 SODA replay cache and the catalog and memory evaluation fixtures. Use the same NumPy and compression versions for byte-level checks.

```bash
export PYTHONPATH=.:experiments/e62_context:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E62_WORK=../external-data/wirevm/e62
python experiments/e62_context/read_comments.py
python experiments/e62_context/learn_tone.py
python experiments/e62_context/check.py
python experiments/e55_session/audit.py "$E62_WORK/toolVSS-e62.zip"
```
