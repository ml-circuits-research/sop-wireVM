# Interpreting a user's words at service entry

We added calendar arithmetic and counted associations between user expressions and observed call arguments, leaving all neural weights fixed.<br>
Complete test paths rose from 305 to 484 of 4,201 with both sources. Filtering for dependence on other arguments produced 492, with the opposite ordering on development.<br>
Keep the filtered version as an offline research candidate because it made fewer wrong proposals on both panels. It still confuses mentions with constraints.

[Protocol](protocol.md) · [Table construction](table.json) · [Frozen inputs](frozen.json) · [Scores](results.json) · [Step-by-step replay](replay.json) · [Transfer](context.json) · [Residual failures](failure.json) · [Examples](examples.json) · [Ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/7f9baec2/dataset/toolVSS/DISCOURSE.md#interpreting-the-users-words-at-entry)

## What the measurement means

We start from the first user message. The policy must choose the method, call time and exact argument dictionary, including optional arguments. A missing, different or extra operation ends that path. It receives the logged result only after choosing the matching call. The archive still supplies both speakers' messages. The policy makes no external calls. This measures how far it can follow the demonstrated service path. The test does not score plausible alternative paths or independently generated dialogue.

The [previous policy](../argument_sources/README.md) supplies all neural weights. Both new sources fill only unassigned roles, using user utterances since the last operation. This applies to entry, departure and local methods. The observed system text remains an input to the previous policy. We froze all conditional predictions before scoring. We also ran both combined policies online against the recorded environment, step by step, checking their complete and exact flags against the frozen ledger at every visited turn. The old paths match the previous ledger individually.

## Main comparison

| Outcome | Previous | Calendar | Phrases | Both | Calendar and filtered phrases |
|---|---:|---:|---:|---:|---:|
| Complete test paths / 4,201 | 305 | 400 | 371 | 484 | 492 |
| Complete test paths with multiple calls / 3,577 | 122 | 181 | 160 | 237 | 243 |
| First call reached exactly / 4,201 | 1,026 | 1,252 | 1,381 | 1,640 | 1,646 |
| Complete paths starting on an unseen service / 3,027 | 193 | 252 | 204 | 267 | 271 |
| Exact local calls / 3,678 | 2,114 | 2,164 | 2,136 | 2,186 | 2,191 |
| Wrong local proposals / 33,219 decisions | 1,095 | 1,058 | 1,075 | 1,038 | 1,033 |
| Exact conditional post-entry sequences / 2,594 | 817 | 846 | 828 | 857 | 857 |
| Wrong proposals / all 42,297 decisions | 2,913 | 2,764 | 2,843 | 2,675 | 2,617 |
| Of which transactional | 836 | 837 | 838 | 839 | 839 |
| Calls proposed before first call / 4,877 earlier turns | 58 | 68 | 64 | 74 | 71 |
| Proposals on 5,000 isolated SODA messages | 47 | 47 | 50 | 50 | 50 |
| Complete development paths / 2,482 | 125 | 210 | 179 | 283 | 272 |
| Wrong proposals / 24,363 development decisions | 1,552 | 1,549 | 1,578 | 1,555 | 1,516 |

The primary comparison uses both sources before filtering. The gain is +4.26 percentage points [3.67, 4.90] on test and +6.37 [5.44, 7.33] on development. Filtering changes those counts by +8 on test and −11 on development. Relative to the previous policy the filtered version gained 189 test paths and lost two, a net +4.45 points [3.83, 5.09]. Its wrong proposals fell overall, but its transactional errors increased by three on test and four on development. At entry alone, incorrect development proposals went from 452 to 535. There were no transactional proposals on SODA. Estimates use 10,000 paired resamples of whole dialogues with the same weights. Both panels have been inspected previously. The decision to retain the filtered version is exploratory.

Local scores condition on recorded prefixes, as in the prior study. An exact local sequence requires only a departure signal at a switch. A complete path from opening also requires the exact destination and arguments. Wrong proposals in the table are counted even on prefixes the policy would no longer reach.

## Why the representation helped

**Time.** The training logs contain 143 first calls with a single distinct day and a supported present-day cue. Of those, 129 identify 1 March 2019. We supply this date only for the simulation. The [interpreter](../../wirevm/tools/entry_evidence.py) uses calendar arithmetic, including ordinal dates within the supplied month and English weekday expressions. Two dates require distinct ordered role cues in the public contract. The existing unit transfer mechanism determines eligibility. The [cue file](../../worlds/dialogue/language-core.csv) is programmed. There is no fallback to this date when the reference is missing.

Advancing the supplied date by 28 days moves 315 of 1,019 proposed calendar arguments at the first test call. It leaves the month unchanged in this simulation. Many ordinal references therefore keep their values. With the same unfiltered phrase table, exact first calls fall from 1,640 to 1,566 and completed paths from 484 to 456. This is sensitivity to an exposed reference frame. Weekday semantics and bare ordinals can still be ambiguous.

**Words.** The [counter](../../wirevm/tools/entry_lexicon.py) sees only earlier user expressions and the first logged method and arguments of the 16,142 training dialogues. It counts each supported one-to-three-word phrase once per dialogue, including opportunities where the field was omitted. It requires a strict majority in each hash half and a pooled Wilson lower bound above both one half and the value's marginal frequency. It excludes numeric values, direct reproductions of the value and redundant longer expressions. A coarse sentence-level negation and uncertainty filter restricts evidence. Conflicting links for the same role result in abstention. Role names must transfer exactly, with enumeration checks against the target schema.

The [14,286-byte table](../../models/toolVSS/entry-names.zip) contains 1,292 associations derived from Schema-Guided Dialogue under CC BY-SA 4.0. Of these 548 pass the additional check after removing each group of examples sharing a different argument's value. The table is used only to recover a possible argument. All proposals stay offline. Training used the corrected cached spaCy-direct readings. Evaluation used rVSS. No language model or manual role labels were added.

**Transfer.** An unseen service can share a domain and fields with training. After excluding the strongest opening domain on test, Services, complete paths still rise from 210 to 309 of 3,545 with both sources, or 312 with filtering. Excluding Events on development leaves 112 to 224 of 2,116, or 223 with filtering. These exclusions were chosen after scoring.

For a separate diagnostic take each proposed phrase binding at the first call. Look up the other argument-value pairs accompanying its supporting training examples. On test cases that have other arguments but share none of those pairs, 141 of 219 unfiltered proposals and 132 of 173 filtered proposals agree with both method and value. The groups can change when competing phrases disappear. This is an observational stress test. It cannot establish causality. Over all first calls, filtering cuts unsolicited phrase bindings from 51 to 12 and incorrect values under the right method from 53 to 37.

## What still breaks

In test dialogue `2_00066`, the reference for today and the expression LA supply the date and city across different turns. The filtered policy follows both operations. In the two lost paths, a question about an earlier result is mistaken for a condition on a later search, and free time is read as a request for free entry. [Source spans and methods](examples.json). The missing distinction is what an expression modifies, whose question it answers and whether the constraint remains active.

Of 4,201 test openings, the filtered version reaches 1,646. It proposes prematurely on 67 paths, lacks a ready method on 800 and has a different ready method on 354. On 76 more it disagrees only about explicit inclusion of a public default. Keeping these as strict misses leaves 1,028 cases with missing candidate evidence and 230 with available but incorrectly chosen arguments. Defaults serve only as a diagnostic. No value was inserted merely because it was the public default at entry. The policy still needs a way to ask for missing evidence.

## Reproduction

Run from the repository root with the [earlier preparation](../argument_sources/README.md#reproduction) and sibling dataset checkout. The verification command uses the committed ledgers and models. Full execution needs the prior raw archive, caches and first-operation grids. The two training-data commands use the corrected spaCy cache.

```bash
source experiments/grounded_entry/env.sh
python "$GND/score_entry.py" --verify
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$GND/observe.py"
python "$GND/freeze_entry.py"
python "$GND/score_entry.py"
python "$GND/replay_entry.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$GND/context.py"
python "$GND/failure.py"
python "$GND/examples.py"
python -m unittest discover -s tests -p 'test_*.py'
```
