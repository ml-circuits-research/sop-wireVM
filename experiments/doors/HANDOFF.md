# Notes for the session working on toolVSS

Branch `ideas/doors`, on top of `451f4448`. Read [README.md](README.md) first: every number below is from it. This page says what is worth taking, where it plugs in, and what to leave.

## What the branch adds

| File | What it is | Touches existing code |
| --- | --- | --- |
| `wirevm/tools/doors.py` | `tool.refer` (contract read from `schemas/proposed/meaning.sop`) and `DoorVM`: one tie from the request to an earlier turn; a run ends on the reached clause or on the question | no |
| `tests/test_doors.py` | three tests on stored readings | no |
| `experiments/doors/` | protocol, sessions built from the E72 datasets, runs, results, post hoc runs, the first probe | no |

Nothing under `wirevm/` was edited. `tests.test_architecture` and `tests.test_doors` pass. The full suite ran 141 tests on a machine without PyTorch, the model archives or a soplang-words-lib checkout: no failure, 35 skipped, 19 errors, of which 13 are `No module named 'torch'`, 5 `Archive SHA-256 mismatch` and 1 the missing checkout. None is in the new files; run the suite again on your machine before taking anything.

## Three findings, in order of use to you

1. **Training solutions must match the evidence the policy is given.** The E72 labels mark a statement as support for a question that names the role by another word. A policy with nothing that relates the two words learns from them to answer anyway: after the source is removed it still gives a statement in 1,018 and 705 of 1,280 runs (`door-label`), against 23 and 5 when those sessions have the question as their solution (`door-word`). This holds for any learned selector trained on `support-pairs-train`, with or without the door.
2. **The source can be chosen by one learned tie, without the request and claim extractors.** With the source present and the same word, the tie ends on the right statement in 640 and 635 of 640 trials. Word order ("Clara is my doctor.") needs no special case. With WordNet noun senses in a word's point, 236 of the 480 alternate-term trials that share a sense pass.
3. **Train on the context lengths you will run on.** A policy trained on one to five statements passes 139 to 180 pairs when eight statements are added; trained on one to seventeen it passes 507 and 501.

## Where it plugs into toolVSS

The seam is the matcher behind `tool.consult`: `chat.consult` → `session.lookup(vm, turn)` → `vm.kb['source_matcher'].consult(sentence, turn, timeline)`, which returns a row with `owner`, `field`, `value`, `turn`, `clause` and `status`.

**Step 1 · a door matcher with the same interface.**

1. Build a `DoorVM` from the user turns of `timeline` and the current question (`doors.machine`).
2. Let the fitted policy run on it (`Model.solve`, two calls at most).
3. On a dead end return `status='absent'`. On a reached clause, hand that statement's wires to the existing `session.claim` (or `source_match.projected_claim`) and return its row only if the claim check accepts it.
4. Leave `tool.remind`, the certified surfaces and decodeNL as they are.

Keep the claim check: the door alone ends on "Perhaps Maya is my customer." and "My customer visited Maya." in all 40 controls of each kind, and the written check refuses both. What the door replaces is the matching of request to claim: E70 found both extracted for 384 of 1,536 questions, and E72 raised that with a fitted scorer over written extractors.

*Gate:* `experiments/e72_support/support_eval.py primary controls earlier` with the door matcher in the archive. Keep it only if the 928 pairs do not drop, the 208 values after removal do, and the 160 withheld controls stay withheld. Watch the 40 age questions, where E72 gives the name every time and the frozen door arms stop in 27 to 39.

**Step 2 · the E72 training labels.** Whatever selector you keep, relabel `support` pairs whose two role words are unrelated under the evidence the selector sees. `data.related()` in this folder does it for "same word" and "shared WordNet noun sense".

**Step 3 · E81's destination.** E81 concluded that one of twelve effects is too broad a goal. Inside the effect "value", the tie names which statement: rank or filter the completed paths of `navigate.py` by whether their source clause is the one the door reaches. The withheld-wording panel and the 12-intervening-statements panel (70 of 100 for every method) are the places to look.

**Step 4 · several questions in a turn.** `DoorVM` allows one tie per run. For "What is my name? What is your name?" run it once per interrogative clause inside an E83 transaction, or lift the limit to one tie per interrogative clause.

## Leave

- **The numbers as chat results.** A run here ends on a wire of the bare machine. Nothing is rendered, and there is no assistant turn in the context.
- **`door-label`.** It is the control that shows finding 1.
- **The encoder changes** (`encoder.py`: pair at depth 0, slot keys, one more level of referring wires). They did not improve the primary outcome over the unchanged encoder. Only the sense symbols earned their place, and they belong with the lexicon work, not in `wirevm/model.py` as they are.
- **The first probe's claim** that the pair at depth 0 lifts accuracy from 82% to 98%. It came from training sessions that had the labelling problem of finding 1.

## Open, cheap to settle on your machine

1. Does the door matcher behind `tool.consult` pass the gate of step 1? You have the reader, the archives and the E72 harness; this branch has none of them.
2. Does replacing one word of the reached clause by an unseen symbol in training, with the question as the solution, make the policy refuse "Perhaps" and "visited" without the written check?
3. Why does lengthened training lose `correction` (24 and 20 of 40) and the age question (3 and 5 of 40)? More sessions with two mentions of one role is the first thing to try.
4. Speakers: all statements here are the user's. Assign some to the assistant and rebuild the solutions from the turn's speaker.

## Reproduce what is here

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1          # sop-llm-dataset at a8797965 beside this checkout
python -m unittest tests.test_doors tests.test_architecture
python -m experiments.doors.run test door-sense 0    # four to six minutes, one CPU core, NumPy only
python -m experiments.doors.report
```
