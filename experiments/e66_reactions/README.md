We let toolVSS choose among reactions compatible with the tone detector using the existing action scores.<br>
On E63, matching the reference reaction rose from 235 to 555 of 4,081. The new rVSS replay changed 32 of 200 answers.<br>
Use E66 on E63 for local review. The E65 branch is diagnostic. General conversation and human preference remain open.

# E66 · Choosing a reaction within a tone

[20 new ten-turn conversations, blind](review-20.md) · [Protocol](protocol.md) · [Automatic criteria](checks.json) · [Original reviewer probes](review-probes.csv)

## Decision

The E65 trace showed that the tone detector could promote a single canned reaction over every other compatible choice. In [the ranking tool](../../wirevm/tools/routing.py), the existing priority now goes to the highest-scoring single reaction of the detected sign when the E66 flag is present. The model uses the existing scored context. The prior default is retained as a fallback. An explicit intent can still take precedence, and all earlier request, sign and execution checks remain. No classifier weights, lexical tables or response forms changed. A later turn can change because it sees a different previous response.

The [E65 diagnostic](../e65_choice/held.json) was already visible. The reference here is the family of a matching opening sentence of a SODA answer. It is a weak indicator of conversational suitability. The 4,081 cases are those whose opening belongs to one of the ten reaction families in the original tone table. Selection uses the original answer only for evaluation.

| Outcome | E63 | E66 on E63 | E65 | E66 on E65 |
|---|---:|---:|---:|---:|
| Same reaction / 4,081 | 235 | 555 | 235 | 601 |
| Same family across all 10,434 cases | 2,680 | 3,000 | 3,131 | 3,497 |
| Opposite sign / 2,933 polarized comments | 42 | 42 | 42 | 42 |
| Exact repeats / 1,992 SODA turns | 12 | 12 | 14 | 14 |
| Distinct texts across those turns | 50 | 60 | 55 | 67 |
| Script questions / 160 | 36 | 36 | 49 | 49 |
| Script repeats / 160 | 1 | 1 | 1 | 3 |
| Long replay repeats / 200 archived turns | 21 | 21 | 17 | 18 |

[Totals](selection.json) · [Families](families.csv) · [Paired decisions](changed-00.csv), [part 2](changed-01.csv), [part 3](changed-02.csv) · [Replays](replay.json) · [E63 branch](e63/toolVSS-e66-e63.json) · [E65 branch](e65/toolVSS-e66-e65.json)

The E63 branch gained 7.84 points within the reaction families, above the three-point criterion. Of 1,683 changed actions on isolated messages, 468 added a reference match, 148 removed one, and 1,067 matched neither way. No change crossed the sign boundary. The celebration family rose from 0 to 105 matches out of 500. The basic positive reaction fell from 164 to 67 out of 500. The intervention can introduce unwarranted specificity.

Both variants retained 5/6 script contrasts, 8/9 persona checks, 21/21 scripted restrictions, 500/500 paired memory sessions and 99/100 catalog records. Direct action and unrelated activation counts remained 186/225 and 39/5,251 for the [E63 branch](e63/intents.json), and 187/225 and 46/5,251 for the [E65 branch](e65/intents.json). The E65 parent remains excluded under its [earlier decision](../e65_choice/README.md).

## Reading real replies

[Additional rVSS replay](review-20.md) · [Frozen sources](long-sources.csv) · [Counts and input checksum](long-results.json) · [Answer key](review-key.csv) · [E63 script comparison](e63/review-20.md) · [E65 script comparison](e65/review-20.md)

We sampled 20 of 135 eligible conversations by hash, excluding the earlier replays and E65 decision cases. Each assistant received the first ten messages of one speaker, read by rVSS. All 200 messages had readings. Each assistant saw its own earlier replies. These are fixed replays and the user cannot adapt. Thirty-two replies changed in 12 conversations. Eight conversations were identical throughout. Distinct outputs rose from 38 to 43. Both had seven exact repeats, zero blanks, and tone evidence on 26 turns. E63 asked 33 questions, E66 asked 31. No human judgments have been counted.

On a change from excitement to misery, E66 gave “That sounds really tough.” In an isolated birthday announcement it asked “Why is that?” The question about a new car was “Where was it?” These are examples of remaining problems with event relevance. Tone priority cannot supply missing knowledge or a good question about the current topic.

## Reproduction

The [two archives](models.json) differ from their respective parents by one flag. The 5,874,180-byte local candidate can be assembled from files in Git using the E63 dependencies. Full evaluation additionally needs the E65 frozen cases, E58 replay and local SODA and rVSS inputs.

```bash
export E66_WORK=../external-data/wirevm/e66
python -m experiments.e66_reactions.assemble_reactions
python -m wirevm.converse --strategy toolVSS --models "$E66_WORK/toolVSS-e66-e63.zip" --explain --ask "I was excited at first, but now I'm miserable."
export PYTHONPATH=.:experiments/e65_choice:experiments/e64_questions:experiments/e63_support:experiments/e62_context:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
D=experiments/e66_reactions
python "$D/paired.py"
for parent in e63 e65; do
  python "$D/verify.py" "$parent"
  python experiments/e55_session/audit.py "$E66_WORK/toolVSS-e66-$parent.zip"
done
python "$D/report.py"
python "$D/review_long.py"
python -m unittest discover -s tests -p 'test_*.py'
```
