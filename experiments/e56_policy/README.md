We fitted a frequency-based toolVSS router and evaluated 20 fixed eight-turn dialogues against E48.<br>
Empty replies fell from 24 to zero. The router handled all 20 closings, but got only 1/6 contrasts right and repeated more often.<br>
Keep E56 for local review. It misses the conversation floor. The public demo is unchanged.

# E56 · Can a small router choose a conversational tool?

[Read all 20 pairs before looking at the key](review-20.md) · [Original criteria](protocol.md) · [E48](e48-panel.json) · [E56](e56-panel.json) · [Local ZIP](../../models/toolVSS-e56.zip)

The 20 scripts were fixed in commit c67970b5 before fitting. They were written for diagnosis, not sampled from SODA. These pairs are independent of the stopped E54 experiment. Both systems received the same user turns and their own previous replies. A fixed user script cannot adapt to an unexpected question. Human preference is pending. The A/B layout is randomized per conversation, with 10 cases per order. [Scoring key](review-key.csv)

| Metric | E48 | E56 |
|---|---:|---:|
| Blank / 160 | 24 | 0 |
| Questions / 160 | 84 | 24 |
| Exact repeat in the same conversation | 1 | 7 |
| Unique nonempty replies | 90 | 55 |
| Greeting family / 6 | 0 | 3 |
| Closing family / 20 | 0 | 20 |
| Correct persona realization / 9 | 0 | 6 |
| Correct final tone after contrast / 6 | 1 | 1 |
| No question when requested / 13 | 3 | 13 |
| Avoided advice markers / 8 | 7 | 8 |
| Named value and source / 14 | 10 | 14 |

E56 asked questions on 15% of turns, below the 20–50% range. [The earlier 80-turn diagnostic](../e50_dialogue/e56.json) gives 30%, against 80% for E48. A question is a response containing “?”. Social and tone checks match the opening phrase against the published families. A polite acknowledgement can be acceptable without satisfying a precise tone label. The advice check screens a small fixed list of advice patterns. It can miss indirect advice. The first scoring pass failed to count a supported inference for both models. We corrected the evaluator to accept a proof alongside a memory citation and verified that the paired transcripts were byte-identical. Previously the value counts were 9 and 13.

[Diagnostics](toolVSS-e56-diagnostic.json) show four immediate repetitions. In four of the six contrast cases the scoped word table exposed no tone. In one more case the router ignored a positive signal. A hearing of “My boots started to leak” triggered a fun reaction. “What happened next?” can repeat when it is the only form for its action. The ability to select a reflection exists in the VM, but the training set includes no successful reflection labels. The classifier therefore cannot choose it. The other low-support event actions can have as few as one training instance.

## Evidence, overlap and scope

* [The learned routing test](../e55_session/toolVSS-e56.json) selected consultation for 1,000/1,000 simulated queries. Both values and their sources passed in each of 500 two-owner sessions. E55 added the hand-coded projection and lookup. Unlike E42, these use original turns regardless of the earlier response. The classifier learns whether to consult. Consult, remind, say and halt are deterministic once that route is selected.
* [Regression tests](toolVSS-e56-controls.json) retain 455/912 single-message evidence checks and 99/100 catalog records with all three operations correct. Of 712 multi-turn inference cases, 256 passed. In each inference panel eight asserted answers disagreed with gold. The failed catalog lookup fell through to an unrelated social reply. The direct and scoped mood controls scored 18/40 and 8/48 respectively.
* Twelve normalized script prompts already occur among inherited controlled examples. No claim of full test novelty is made. SODA and practice selection exclude normalized script prompts. The original panels are now visible development data.
* [Complete route traces](e56-panel.csv) and [baseline](e48-panel.csv) show a decline in surface variety. Zero blanks alone gives no evidence that the answers are appropriate. The system is still far from a reliable general chatbot.

## Training inputs and decisions

The [published data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/9818223dca5c3bdf6a1ca8767c1add3ebfce4a83/dataset/toolVSS) provide 51,118 speech examples, 870 weakly labeled persona questions and inherited v2 sources. Selection caps each new speech action at 4,000 and downsamples non-question responses. Of the 51,118, 40,432 came from SODA and 17,278 rendered a question. The 870 persona examples use existing SODA questions and [offline field hints](requests.csv). We checked every new call trace against the original inputs, rendered text and output fingerprint. These checks cannot validate conversational suitability.

[Fit](fit.json) used 59,854 observations including 3,581 memory examples, 2,983 inference examples, 1,104 catalog examples and 198 tone controls. E56 estimates frequency ratios for hashed words, roles, adjacent pairs, predicates, previous assistant words and observable context. The prior mass equals the number of action classes. We sum quantized log lifts and the log prior. A unanimous contextual count with at least three observations ranks its action first. The VM skips unavailable operations and retries refused branches. Only successful halts commit. There is a final certified acknowledgement option. The E48 VSA parameters score catalog and inference continuations. No new neural model or LLM labeler was used. The ZIP is 4,701,993 bytes. The repository supplies the tool implementations and the checksum-pinned KB dependencies.

Verb form candidates are generated from Princeton WordNet 3.1. The compact table contains the original license. It is an approximation, since the syntax reader provides auxiliaries and negation but no tense feature. Eligibility now uses clause form and discourse to exclude isolated time mentions as a greeting or closing. The recorded E53 examples are regression checks.

## Reproduction

Use the sibling sop-llm-dataset checkout and the project Python environment. Fit from the archived inputs with

```bash
export PYTHONPATH=.:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E56_WORK=../external-data/wirevm/e56
mkdir -p "$E56_WORK"
python experiments/e56_policy/fit.py
cmp "$E56_WORK/toolVSS-e56.zip" models/toolVSS-e56.zip
```

With rVSS and the E41/E48 external evaluation fixtures available, run

```bash
python experiments/e56_policy/evaluate.py models/toolVSS-e48.zip e48
python experiments/e56_policy/evaluate.py models/toolVSS-e56.zip e56
python experiments/e56_policy/evaluate.py blind
python experiments/e56_policy/regression.py models/toolVSS-e56.zip
python experiments/e56_policy/diagnostics.py models/toolVSS-e56.zip
python experiments/e55_session/audit.py models/toolVSS-e56.zip
python experiments/e50_dialogue/panel.py models/toolVSS-e56.zip e56
python -m wirevm.converse --strategy toolVSS --models models/toolVSS-e56.zip --explain --ask "My name is Ada. Your name is Borel." --ask "What is my name?" --ask "What is your name?"
```

Optional raw reconstruction uses the E51 selection and the E53 coverage caches, then examples.py and extra.py in this directory. Use the repository's existing relative paths. The fitter checks archived data manifests on read.
