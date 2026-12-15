We checked repeated social replies and failures of catalog lookup without changing E57 weights.<br>
Consecutive social repeats fell from four to zero on 20 development scripts and from one to zero on 500 SODA conversations.<br>
Keep refusal handling for evaluation. A larger conversation repertoire is still needed.

# E58 · What replaced the repetition?

[Protocol](protocol.md) · [Metrics](result.json) · [Every changed script answer](scripts-changes.csv) · [Every changed SODA answer](soda-changes.csv)

During execution an optional guard rejects already used social wording among the eight most recent assistant turns. For event questions the remaining alternatives include another eligible question, acknowledgement and understanding. After other rejected repetitions only neutral alternatives are retained. Greeting, closing, acknowledgement, scope and clarification are exempt. Factual answers and persona facts remain repeatable. If an actual catalog inspection fails or a grounded value cannot be rendered, the fallback is restricted to clarification or explicit uncertainty. These constraints are programmed. The ranking of the remaining alternatives comes from E57.

| Panel | E57 | E58 |
|---|---:|---:|
| 160 script turns, repeats anywhere in session | 7 | 1 |
| 160 script turns, questions | 23 | 20 |
| 1,992 SODA turns, repeats anywhere in session | 10 | 8 |
| 1,992 SODA turns, same action as previous turn | 501 | 502 |
| 1,992 SODA turns, unique responses | 66 | 66 |
| Empty across the two panels | 0 | 0 |
| Correct on all three catalog operations | 99/100 | 99/100 |

On the 500-dialogue sample the guard fired only twice. A scripted “What happened next?” sometimes became “That makes sense.”, which can still be unhelpful. One failed catalog lookup and its changed-value rerun now return “I'm not sure.” in place of an unrelated positive reaction. This does not fix the lookup. The [memory diagnostic](../e55_session/toolVSS-e58.json) stayed at 500/500. E58 still fails the question-rate, persona and contrast criteria on development scripts. No human preference is inferred.

The SODA sample is selected by hash from modules 120–144. Existing speaker-1 utterances are replayed with the system's own responses using the archived spaCy-direct circuits. The dialogue partners in the original SODA scripts were different. The measure probes loops under replay. It does not simulate a caller who reacts to our answers.

## Local review

[20 blinded pairs against E48](review-20.md) · [E58 calls and source traces](e58-panel.csv) · [Panel results](e58-panel.json) · [Key](review-key.csv)

[Eight reviewer probes](probes.csv) include eligibility, estimated tense, selected action and actual response in fresh sessions. Greeting eligibility still leaves the model free to pick a different action.

These are the same visible development scripts as E56, with the two columns randomized again. The answers on each side depend only on that system's session. No one has scored the pairs yet. This is separate from E54.

The exact 4,704,895-byte ZIP can be rebuilt with NumPy from the versioned E56 base and E57 count table. The assembly checks its SHA-256 and requires no training data. Running chat requires the normal reader environment.

```bash
python experiments/e58_replies/assemble.py ../external-data/wirevm/e58/toolVSS-e58.zip
python -m wirevm.converse --strategy toolVSS --models ../external-data/wirevm/e58/toolVSS-e58.zip --explain --ask "My name is Ada. Your name is Borel. What is my name?"
```

## Reproduction

Start from the E57 assembly environment. The following commands produce the fixed 500-session sample and an E58 ZIP under external-data. The E41 evaluation fixtures and the original rVSS configuration are needed for catalog and script replay.

```bash
export PYTHONPATH=.:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E58_WORK=../external-data/wirevm/e58
python experiments/e57_affect/assemble.py
python experiments/e58_replies/sources.py
python experiments/e58_replies/compare.py
python experiments/e58_replies/review.py
python experiments/e55_session/audit.py "$E58_WORK/toolVSS-e58.zip"
```

The model can also be built without running evaluations using the build function in compare.py. The archive SHA-256 is 61e8004b521babd2d9a063492fb267cdbd3d25d025370f8444ede59e6094c9d9.
