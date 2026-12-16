# E68 · Does a follow-up preserve the event?

We required evidence for the same verb and argument structure in at least two training conversations with distinct prompts.<br>
The two variants retained 48.42% and 47.03% of the earlier questions verbatim, below the 50% minimum.<br>
Stop the comparison. Keep [E66](../e66_reactions/README.md) for local review. The public demo stays unchanged.

## What to read

[20 changed answers in blind order](new-questions.md) · [20 for the pooled variant](pooled/new-questions.md) · [Original scripts](review-20.md) · [Pooled scripts](pooled/review-20.md) · [Decision](checks.json)

Each short sample contains one unseen normalized message per conversation, with different answers from the control and the variant. Selection uses the [frozen hash rule](protocol.md) and does not use the reference reply. The variants can share prompts. The samples illustrate changes only. No human preferences have been recorded. Keys are separate for [strict](new-questions-key.csv), [pooled](pooled/new-questions-key.csv), [strict scripts](review-key.csv) and [pooled scripts](pooled/review-key.csv).

## Training and limitations

[Fit](fit.json) · [Evidence by cue](roles.json) · [Pooled evidence](pooled.json) · [Source positions](https://github.com/ml-circuits-research/sop-llm-dataset/tree/cb438c1d6e31ee83fd30bc04447b9df68d0b21b0/dataset/toolVSS/soda-continuation-roles-v1) · [SODA attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/cb438c1d6e31ee83fd30bc04447b9df68d0b21b0/README.md)

E68 reuses all 10,723 source positions from [E67](../e67_events/README.md). Its [structural filter](../../wirevm/tools/argument_roles.py) compares predicates, direct arguments, linked prepositions, subordinate verbs and modal auxiliaries. It also checks explicit quantities against singular pronouns. The [word lists](../../worlds/dialogue/argument-roles.csv) are approximate. The quantity check can reject a pronoun that actually refers to the whole event. The original table has 1,481 supported structures across 979 cue and question pairs.

E68b pools distinct conversations and prompts for each question and structure across cues. The initial E67 cue still has to match. This gives 625 supported pairs across 151 questions. E68b also fixes a topic check. The target of the topic relation is interrogative in “What was your dream about?” and a pronoun in “What did you like about it?” After “I had a strange dream about a ship.” the first variant asks about the topic again. The second asks “What happened next?” The two changes were tested together. Their separate effects on the totals are unknown.

## Transfer

[Original](../e67_events/transfer.json) · [Strict](transfer.json) · [Pooled](pooled/transfer.json) · [First strict changes](changes-00.csv) · [First pooled changes](pooled/changes-00.csv)

We replayed all 19,058 E67 opportunities with the same archived input and an empty session. The filters restrict E67 proposals. Selection totals include a different question replacing the original one.

| Measure | E67 | E68 | E68b |
|---|---:|---:|---:|
| Selected questions | 12,148 | 6,210 | 6,255 |
| Same as E67 | 12,148 | 5,882 | 5,713 |
| Different question selected | 0 | 328 | 542 |
| Exact matches with the next turn | 901 | 821 | 834 |
| Selected on unseen prompts | 8,741 | 3,733 | 3,778 |
| Matches on those prompts | 472 | 400 | 403 |
| Percentage among selections | 5.40% | 10.72% | 10.67% |
| Matches lost / gained on unseen prompts | — | 74 / 2 | 79 / 10 |

The rate rises as the filters reject many inputs. Both variants lose absolute matches. They retain more than 70% of the original matching count and both fail the identical-question criterion. Identical wording measures stability, with no direct evidence of semantic adequacy. The topic check in [checks.json](checks.json) is an additional regression diagnostic from inspecting E68.

## Replays with history

[Strict totals](paired.json) · [Pooled totals](pooled/paired.json) · [Strict changes](soda-changes.csv) · [Pooled changes](pooled/soda-changes.csv) · [Strict probes](probes.csv) · [Pooled probes](pooled/probes.csv)

| Measure | E66 | E67 | E68 | E68b |
|---|---:|---:|---:|---:|
| Replies changed relative to E66 in 1,992 turns | 0 | 33 | 26 | 25 |
| Changed replies using learned questions | 0 | 16 | 12 | 11 |
| Questions in 1,992 turns | 246 | 246 | 244 | 244 |
| Repeats in a session | 12 | 12 | 12 | 12 |
| Empty replies | 0 | 0 | 0 | 0 |
| Questions in 160 script turns | 36 | 41 | 37 | 37 |
| Different texts in 200 long replay turns relative to E66 | 0 | 7 | 1 | 1 |

The variants retain 21/21 restrictions, 5/6 contrasts, 8/9 persona checks, 99/100 catalog cases and 500/500 memory sessions on the [strict](../e55_session/toolVSS-e68.json) and [pooled](../e55_session/toolVSS-e68b.json) archives. The two cases with looking at the moon and looking for a car are distinguished. Both answer “What does it say?” for a letter from a friend. Both say “That makes sense.” on a birthday announcement. E68b still asks “What type are you looking for?” after the speaker already names a particular game. Grammatical compatibility alone leaves the information need unresolved.

## Original review probes

[Four checkpoints on the eight archived E53 readings](reviewer.csv) separate structural eligibility from the optional intent proposal and final choice. All four allow a greeting after “Good morning!” but rank `start`, `well` and `meet` first and choose “What's on your mind?” The two statements about needing a break get “That makes sense.” even though explicit negation correctly suppresses the event in the second one.

## Reproduction

Build the [strict](model.json) and [pooled](pooled-model.json) archives and recount the checks with committed files alone. For the rest, use the exports in [E67](../e67_events/README.md) and its survey and census caches. Pooling reads the two published dataset modules directly.

```bash
python -m experiments.e68_roles.assemble_roles
python -m experiments.e68_roles.assemble_roles --pooled
python experiments/e68_roles/decision.py
python -m experiments.e68_roles.reviewer
export E68_WORK=../external-data/wirevm/e68
export PYTHONPATH="$PYTHONPATH:experiments/e68_roles"
D=experiments/e68_roles
python "$D/fit_roles.py"
python "$D/pool.py"
for option in '' '--pooled'; do
  python -m experiments.e68_roles.assemble_roles $option
  python "$D/audit_roles.py" $option
  python "$D/compare_roles.py" $option
done
for name in e68 e68b; do
  python experiments/e55_session/audit.py "$E68_WORK/toolVSS-$name.zip"
done
python "$D/decision.py"
python -m unittest discover -s tests -p 'test_*.py'
```
