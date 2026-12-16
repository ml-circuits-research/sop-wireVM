We fitted 19 question forms to SODA events with an identified speaker, verb and argument.<br>
The extension changed zero of 1,992 replies in the primary replay. Only 183 of 1,264,254 adjacent pairs licensed a question.<br>
Keep E63 for review. E64 fails the predeclared minimum of ten additional event questions.

# E64 · Questions about the speaker’s event

[Protocol](protocol.md) · [Fixed comparison](paired.json) · [Changed turns](changes.csv) · [Memory audit](../e55_session/toolVSS-e64.json) · [Review probes](review-probes.csv)

## Decision

| Replay | E63 questions | E64 questions | Identical repeats, either | Changed turns | Blanks |
|---|---:|---:|---:|---:|---:|
| 500 SODA conversations, 1,992 turns | 247 | 247 | 12 | 0 | 0 |
| 20 scripts, 160 turns | 36 | 36 | 1 | 0 | 0 |
| 20 longer SODA conversations, 200 turns | 18 | 18 | 21 | 0 | 0 |

These panels were already visible in earlier experiments. The two models gave identical answers and actions throughout. No new blind preference judgment is possible here. The 13 no-question and 8 no-advice checks passed. The two-owner audit retained 500/500 paired successes with source evidence. Full catalog success remained 99/100. No changes were deployed to the browser.

## What the table learned

The source is the training split of SODA modules 0–119. From 5,756,120 adjacent pairs, 3,773,654 end the first turn with a readable declarative sentence. The next turn contains a question mark in 1,148,227 of those. The first eligible question survives exclusions, form, length and graph filters in 675,190 cases. A broad lexical comparison finds 84,207 pairs sharing a predicate or nominal, including 57,768 sharing a predicate. This screen disregards who did what.

A separate diagnostic starts with those same 675,190 cases. The simple first-person event extractor accepts 27,660. Of those, 3,826 have the same predicate lemma somewhere in the question and 2,649 have a single interrogative with the addressee as subject and a matching predicate. The counts here include common verbs excluded from lexical mining. The first-person restriction and verb matching both discard substantial evidence. This diagnostic does not measure semantic relevance.

The actual training filter also requires limited surrounding vocabulary, the observed verb form, and an attached argument when the noun is named. There are 813 observations from 813 conversations. The frequency table retains 19 forms across 15 predicate and role keys. Its support counts are per conversation. The [evidence module](https://github.com/ml-circuits-research/sop-llm-dataset/tree/be30034cd1ab24874d29a1ed740c31f72be3a9e7/dataset/toolVSS/soda-event-questions-v1) contains the source IDs, positions and arguments for all 813, including rejected forms. SODA credit and terms are in the [dataset README](https://github.com/ml-circuits-research/sop-llm-dataset/blob/be30034cd1ab24874d29a1ed740c31f72be3a9e7/README.md).

[Survey](training.json) · [Diagnostic counts](overlap.json) · [Mining](mine.json) · [Fit and archive digest](fit.json) · [Learned forms](frames.json) · [Knowledge base](../../worlds/dialogue/question-roles.csv)

E64 adds an optional input to the existing tool.ask-event. The model learns the forms, argument support and frequency order. The insertion position among eligible actions is a fixed experimental choice. A selected question must pass the reader, decodeNL, exact re-reading and participant and attachment checks. A recent question, a user restriction, an unresolved pronoun or an unrepresented modifier can block it. The traces identify the actual subject, predicate and argument wires and give one supporting source for the form. The source example may use a different noun. The table is separate from session facts.

## Coverage and selection

[Transfer counts](transfer.json) · [183 candidates](census-0.csv) · [Reader comparison](isolated.csv) · [Diagnostic totals](diagnosis.json)

| Stage in modules 120–144 | Count |
|---|---:|
| Adjacent messages from different speakers | 1,264,254 |
| Final readable declarative sentence meeting the initial filter | 830,150 |
| Single-sentence inputs among these | 148,871 |
| Eligible simple first-person events | 6,350 |
| Events with an indexed predicate and role | 826 |
| Available questions | 183 |
| Form and reading checks passed | 183 |
| Explicitly named object | 32 |
| New noun binding in this frame | 4 |

Availability is 0.0145% of all pairs and 2.88% of the eligible events. The other 6,167 eligible events produce no suggestion. The 183 occurrences contain only 71 normalized prompts and 16 different suggestions. One question, “What type are you looking for?”, accounts for 85. Just 29 suggestions literally occur as a sentence of the original answer. Exact overlap and valid readings leave conversational appropriateness unresolved. A new binding only means that the frame used a noun absent from its retained evidence. Two of the four new bindings ask about cars.

In a separate diagnostic, allowing the final sentence of a longer message yields 342 proposals across the full census, without checking earlier clauses for restrictions. That change alone would still give low coverage. We also ran the full policy on the 183 isolated inputs from the original census with an empty history. It chose the event question in 125 cases with archived spaCy-direct inputs and 123 with rVSS. Each chose two new bindings. This sample was selected on the archived readings, so it cannot estimate the overall difference between readers.

For example, “I got a new car.” gives “What kind of car did you get?” in the rVSS regression test. “I got a cold.” has no supported binding. “I started learning the piano.” has an identifiable predicate but lacks a supported question. On “Hi, I'm looking for a new shirt.” the policy still prefers a greeting. The eight [reviewer probes](review-probes.csv) also distinguish structural permission from the answer actually chosen.

## Reproduction

The first command needs the repository and the E63 build dependencies only. Fitting from the published CSV requires the sibling dataset checkout. Full mining uses the E56 and E58 environment, the archived SODA circuits and local WordNet. All intermediate files stay under external-data. The reader audit requires soplang-nlu or the matching local rVSS cache.

```bash
export E64_WORK=../external-data/wirevm/e64
python -m experiments.e64_questions.assemble "$E64_WORK/toolVSS-e64.zip"
export PYTHONPATH=.:experiments/e64_questions:experiments/e63_support:experiments/e62_context:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
D=experiments/e64_questions
python "$D/fit_frames.py" --published
# Optional full mining from the original training split
python "$D/survey.py"
python "$D/explore.py"
python "$D/mine_frames.py"
python "$D/fit_frames.py"
python "$D/overlap.py"
# Evaluation
python "$D/transfer.py"
python "$D/compare_frames.py"
python "$D/diagnose.py"
python "$D/review_probes.py"
python experiments/e55_session/audit.py "$E64_WORK/toolVSS-e64.zip"
python -m unittest discover -s tests -p 'test_*.py'
```
