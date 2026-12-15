# Doors · protocol

Written before any test trial was scored. [E81](../e81_navigation/README.md) ended with the remark that a stronger
goal has to say what would count as an answer, the entity and the requested relation. This experiment tests one
concrete form of that on the [E72](../e72_support/README.md) material: the destination is a nominal of the request
itself, the move is a tie from it to an earlier mention, and a run ends on the statement the tie reaches or on the
question.

## Fixed

- **Data.** The published E72 splits in sop-llm-dataset at `a8797965`: `support-train-v1` (47 roles, 24 names),
  `support-calibration-v1` (12 roles), `support-test-v1` (1,280 trials on 20 roles and 16 names),
  `support-controls-v1` (400) and the rVSS readings `support-syntax-v1`. Roles and names are disjoint across splits.
- **Working memory.** Every earlier statement and the question, each as a `dialog.turn` with the reader's wires,
  all spoken by the user as in E72. No assistant turn, session record, lookup, lexicon or extractor.
- **Calls.** `tool.refer mention= to=` (contract of `schemas/proposed/meaning.sop`) and `tool.halt`, with the
  legality of [`wirevm/tools/doors.py`](../../wirevm/tools/doors.py): one tie from a nominal of the request to a
  nominal of an earlier turn; an end on a clause that holds the tied nominal, or on an interrogative clause of the
  request.
- **Training sessions.** 4,000 sessions sampled from the training roles by `data.sample` with seed 7201: one to
  five statements about two roles and both owners, and a question. Kinds: answer 40%, update 12%, weak 14%,
  absent 14%, unasked 20%. The solution of a session is the tie to the latest earlier mention of the asked role of
  that owner, when there is one, then the end: on that statement when it states the holder and the question asks
  for the holder, on the question otherwise. Labels come from the simulator's columns.
- **Model.** `wirevm.model.Model(dim=1024, hidden=128)`, ten epochs, seeds 0 and 1. No threshold and no
  calibration step.
- **Arms.**

  | Arm | Encoder | A request that names the role by another word than the statement |
  | --- | --- | --- |
  | `repo-word` | `wirevm.model.Encoder` unchanged | solution: the question (no tie) |
  | `door-word` | pair at depth 0, slot keys, one more level of referring wires | solution: the question |
  | `door-sense` | the same, and WordNet 3.1 noun senses added to a word's point | the tie when the two words share a noun sense, else the question |
  | `door-label` | as `door-word` | the tie, always: the E72 labels as they are |

  The first three arms give a tie across two different words as a solution only where the policy is given
  evidence that relates the words. `door-label` shows what the E72 labels do without such evidence.
- **Primary outcome.** The E72 pair, for each of the 1,280 trials: with the source present the run ends on the
  source statement; with that statement alone removed the run ends on the question. Reported for every arm and
  seed. No arm is selected on test results.
- **Secondary.** Source present: right, another statement, stopped. Source removed: stopped, gave a statement.
  By original and alternate term, by the evidence between the two words (same word, shared sense, none), by
  question form and word order, both swaps. The 400 controls by kind. The same 2,560 runs with eight statements
  about calibration roles inserted (load). Sessions sampled from the calibration roles.

## Reference numbers, and why they are not the same measurement

E72 reports 80 of 1,280 pairs for its parent and 928 for its scorer, 1,072 correct with the source present, 16 wrong
citations and 208 wrong values after removal. Those are replies of the whole chat build, rendered and checked; its
scorer uses written request and claim extractors, WordNet person senses and SODA neighbourhood counts. Here a run
is the policy on the bare machine and ends on a wire. The comparison says whether the source can be chosen and
withheld by a learned tie; it says nothing about a reply.

## Seen before this was fixed

- The first probe on a split of the E70 panel ([first-probe](first-probe/README.md)).
- Scores on sessions sampled from the calibration roles. They changed two things: a run now ends on the reached
  clause, not on the neighbouring nominal, so that the end is a choice the policy makes from the clause's own slots;
  and a tie across two different words is a solution only with evidence.
- For the test questions, only which evidence relates the asked word to the role word (640 same word, 480 shared
  sense, 160 none). No run of any model on a test trial or control.

## Not covered

A statement withdrawn by a later denial of the same name cannot be built from the training texts (their denials
name another person); the `withdraw` control is scored and reported, with no training case behind it. Speaker
changes, pronouns, several questions in one turn, rendering and any conversation beyond these templates are
outside this experiment.
