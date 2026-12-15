# First probe · a tie on a split of the E70 panel

> Kept as it was run, before the [experiment on the E72 material](../README.md). That experiment changes the end of a run and does not confirm the gain from the pair at depth 0.

We kept every earlier turn in working memory as the reader wrote it and let the repository's own model choose a tie from a nominal of the question to a nominal of an earlier turn.<br>
On eight fields never seen in training the right source was reached in 250 of 256 questions, against 139 to 165 when the model chose the answer wire directly.<br>
Exploratory: a split of the published E70 panel, single copular statements, one speaker, no rendering.

Run at sop-wireVM `05427645` and sop-llm-dataset `a8797965`. The scripts carry their own machine and register `tool.refer` themselves; they do not use `wirevm/tools/doors.py`.
Python 3 with NumPy, one or two CPU cores, about 40 to 60 seconds per run.

```sh
cd experiments/doors/first-probe      # the scripts import each other by name
python3 door_probe.py    ../../.. ../../../../sop-llm-dataset door_probe.json      # arms A and B, 20 runs
python3 door_followup.py ../../.. ../../../../sop-llm-dataset door_followup.json   # shallow pair, dead end, 8 runs
python3 door_errors.py   ../../.. ../../../../sop-llm-dataset                      # where arm B ties when wrong
python3 count_exits.py ../../../../sop-llm-dataset                                 # counts, no model
```

## Setup

- Data: `toolVSS/semantic-memory-v1` (768 sessions, 1,536 questions) with the rVSS readings kept in
  `readings/e70-memory-rvss.jsonl.gz`.
- Working memory: the four statements as four `dialog.turn` wires with their `syntax.*` wires, then the question.
  No session extractor, no `tool.ctx-find`, no lexicon.
- Model: `wirevm.model.Model(dim=1024, hidden=128)`, ten epochs, seeds 0 and 1.
- Split: eight of the 24 fields held out (`[3, 4, 8, 10, 11, 15, 16, 19]`, fixed seed). A training session never
  shows a held-out field, not even in its distractor statements: 704 training questions, 512 test questions, of
  which 256 ask with the same word as the statement and 256 with the alias. The 16 names occur on both sides.
- Labels: the tie and the answer wire come from the generator's columns (`user_turn`, `user_value`, ...).

| Arm | Legal calls |
| --- | --- |
| A | `tool.halt answer=` on a nominal of an earlier turn |
| B | `tool.refer mention= to=` (contract of `schemas/proposed/meaning.sop`) from a nominal of the question to a nominal of an earlier turn; then `tool.halt`, legal only on a nominal that shares a clause with the tied one |
| + shallow pair | the pair term of a two-parameter call is also bound on the two wires at depth 0, beside the depth-3 pair of `Encoder.encode` |
| C | B plus `tool.halt` on the question's own interrogative clause as a dead end; every training case is also given with its source statement replaced by a same-owner, same-shape statement about a third field |

## Results, same word as the statement, 256 test questions, seeds 0 / 1

| Arm | Source present: right source and value | another answer | stops | Source replaced: stops | an answer |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 165 / 139 | 91 / 117 | no such call | not run | not run |
| B | 212 / 209 | 44 / 47 | 0 / 0 | 0 / 0 | 256 / 256 |
| B + shallow pair | 250 / 250 | 6 / 6 | 0 / 0 | 0 / 0 | 256 / 256 |
| C | 246 / 177 | 0 / 0 | 10 / 79 | 245 / 256 | 11 / 0 |
| C + shallow pair | 246 / 229 | 0 / 0 | 10 / 27 | 252 / 256 | 4 / 0 |

Arms A and B without the dead end: `door_probe.json` gives 165 / 139 and 209 / 207 (B differs by a few cases
in `door_followup.json` because the dead-end call is on its menu there).

- Arm A scores the same on the alias questions (164 / 142): it does not use the field word. In the arm B run
  inspected (`door_errors.txt`, seed 0, 47 errors) every error ties to the same owner's other field; the owner is
  never wrong and the tie always starts from the asked nominal.
- Inverted statements ("Clara is my doctor.") behave like direct ones: arm B 103 / 101 of 128 against 106 / 106.
- Question form also held out (64 questions per form, arm B, both seeds): 51 / 50, 49 / 49, 56 / 56, 56 / 56.
  Arm A: 32 to 36.
- Alias questions ("physician" for "doctor"), source present: B gives the right name in 46 to 48 of 256 and another
  name otherwise; C stops in 234 to 256 and gives another name in 0 to 7.

## Limits

- Not the panel's protocol and not comparable with the E70 table. Two seeds; arm C varies between them.
- One sentence shape, one speaker, four statements. No speaker change, pronoun, correction or longer history.
- A deleted source statement is not a valid control for a trained model: the missing turn is visible. The control
  here replaces the statement and keeps the turn count.
- Nothing is rendered; success is the identity of the halted wire.
- `count_exits.txt`: of the 5,000 isolated SODA messages 1,158 hold an interrogative clause and 540 an imperative
  one (1,633 either); 892 of the 1,158 name "you" or "your".
