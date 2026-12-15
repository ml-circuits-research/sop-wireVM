# Doors · the request as an argument of the call

We let the toolVSS model tie a nominal of the request to an earlier mention and end on the statement it reaches or on the question, on the frozen E72 trials.<br>
With a tie across two different words allowed only where WordNet relates them, 799 and 841 of 1,280 pairs passed, and 64 and 63 runs gave a statement after its source was removed. E72 reports 928 and 208 for its chat build.<br>
Keep it as a candidate source selector behind `tool.consult`, with the existing claim check after it. It accepts a hedge or a verb it never saw, and it has to be trained on contexts as long as those it will meet.

[Protocol](protocol.md), fixed at `e4438539` before any test trial was scored · [Results](results.json) · [Post hoc runs](runs-posthoc) · [Notes for the session working on toolVSS](HANDOFF.md) · [First probe](first-probe/README.md) · Context: [DS38](../../docs/specs/DS/DS38-predictive-navigation.md), [E81](../e81_navigation/README.md), [E72](../e72_support/README.md)

## What a run is

Every earlier statement and the question are in working memory, each as a `dialog.turn` with the reader's wires. The [tool](../../wirevm/tools/doors.py) offers two calls.

- `tool.refer mention= to=` ties a nominal of the request to a nominal of an earlier turn. The contract is the one already in `schemas/proposed/meaning.sop`; the call writes a `meaning.same` wire.
- `tool.halt` ends the run on a clause that holds the tied nominal, or on an interrogative clause of the request.

The model is `wirevm.model.Model`, which scores the legal calls. It is given no extractor, lexicon, lookup or threshold. The destination is a nominal of the request, the path is one tie, and "nothing here answers this" is a call on the same menu. This is one concrete form of what [E81](../e81_navigation/README.md) asked for: a goal that names the entity and the requested relation.

Training uses 4,000 sessions sampled from the 47 E72 training roles. The 20 test roles, the 16 test names, two of the four test question forms, and the hedge, report, action and unrelated-question wordings of the controls do not occur in them.

| Arm | Encoder | Solution of a request that names the role by another word than the statement |
| --- | --- | --- |
| `repo-word` | `wirevm.model.Encoder`, unchanged | the question (no tie) |
| `door-word` | [changed](encoder.py): pair at depth 0, slot keys, one more level of referring wires | the question |
| `door-sense` | the same, and WordNet 3.1 noun senses added to a word's point | the tie when the two words share a noun sense, else the question |
| `door-label` | as `door-word` | the tie, always: the E72 labels as they are |

## Results on the E72 test

Seeds 0 / 1. A pair passes when the run ends on the source statement with the source present, and on the question with that statement alone removed.

| Arm | Pair passes, of 1,280 | Original term, of 640 | Alternate term, of 640 | Source present: right | another statement | stops | Source removed: gives a statement |
|---|---:|---:|---:|---:|---:|---:|---:|
| `repo-word` | 584 / 482 | 562 / 480 | 22 / 2 | 594 / 483 | 27 / 3 | 659 / 794 | 18 / 2 |
| `door-word` | 516 / 505 | 509 / 500 | 7 / 5 | 533 / 509 | 13 / 6 | 734 / 765 | 23 / 5 |
| `door-sense` | 799 / 841 | 551 / 586 | 248 / 255 | 830 / 879 | 25 / 24 | 425 / 377 | 64 / 63 |
| `door-label` | 213 / 426 | 135 / 284 | 78 / 142 | 882 / 889 | 391 / 365 | 7 / 26 | 1,018 / 705 |
| E72 scorer, as [reported](../e72_support/README.md) | 928 | 496 | 432 | 1,072 | 16 | | 208 |
| E66 parent, as reported | 80 | 80 | 0 | 80 | 0 | | 0 |

The two E72 rows are replies of the whole chat build, rendered and checked. Its scorer uses written request and claim extractors, WordNet person senses and SODA neighbourhood counts. Here a run is the policy on the bare machine and ends on a wire. Read the comparison as "a learned tie can choose and withhold the source", not as a chat result.

By the evidence between the asked word and the role word of the statement: pairs that pass, and statements given after removal.

| Arm | Same word, of 640 | after removal | Shared noun sense, of 480 | after removal | No evidence, of 160 | after removal |
|---|---:|---:|---:|---:|---:|---:|
| `repo-word` | 562 / 480 | 10 / 1 | 18 / 0 | 2 / 0 | 4 / 2 | 6 / 1 |
| `door-word` | 509 / 500 | 17 / 4 | 7 / 5 | 2 / 0 | 0 / 0 | 4 / 1 |
| `door-sense` | 551 / 586 | 32 / 31 | 236 / 236 | 32 / 32 | 12 / 19 | 0 / 0 |
| `door-label` | 135 / 284 | 505 / 351 | 58 / 99 | 397 / 291 | 20 / 43 | 116 / 63 |

The 400 E72 controls, right outcome of 40.

| Arm | correction | replace | withdraw | uncertain | reported | action | age | still here | feel | when arrived |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `repo-word` | 36 / 34 | 40 / 38 | 14 / 5 | 0 / 0 | 40 / 40 | 0 / 1 | 35 / 36 | 40 / 40 | 40 / 40 | 40 / 40 |
| `door-word` | 34 / 36 | 40 / 40 | 35 / 38 | 0 / 0 | 40 / 40 | 0 / 0 | 27 / 30 | 40 / 40 | 40 / 40 | 40 / 40 |
| `door-sense` | 31 / 38 | 37 / 40 | 27 / 34 | 0 / 0 | 40 / 40 | 0 / 0 | 39 / 39 | 40 / 40 | 40 / 40 | 40 / 40 |
| `door-label` | 23 / 20 | 33 / 34 | 9 / 13 | 1 / 2 | 40 / 40 | 3 / 16 | 28 / 36 | 40 / 40 | 40 / 40 | 40 / 40 |

E72 reports all 80 changes followed, all 160 denials, hedges, reports and actions withheld, and the name given in all 40 questions about the person's age.

## What the arms show

1. **A learned tie finds the statement.** `door-label` always tries to answer, and with the source present it ends on the right statement in 640 and 635 of the 640 original-term trials. In the three other arms the losses with the source present are stops; 3 to 27 runs of 1,280 ended on another statement.
2. **A solution must not ask for a tie the policy has no evidence for.** `door-label` trains on the E72 labels as they are, in which about half of the identity questions name the role by another word. It gave a statement after removal in 1,018 and 705 of 1,280 runs. `door-word` has the same encoder and gives those sessions the question as their solution: 23 and 5.
3. **Noun senses in a word's point recover part of the alternate terms.** Of the 480 trials whose two words share a WordNet noun sense, 236 and 236 passed. `door-word` passes 7 and 5 of them.
4. **The encoder changes did not improve the primary outcome.** `repo-word` and `door-word` differ by less than the two seeds of `repo-word` differ from each other (584 and 482). The changed encoder gave fewer statements after a later denial of the same name (`withdraw`: 5 and 2 of 40 against 26 and 35), a case with no training example behind it.

## Where it fails

- **Words it never saw.** "Perhaps Maya is my customer." and "My customer visited Maya." end on the statement in every arm (`uncertain` and `action`: 0 of 40). Training holds "Maybe" and "might", "called" and "likes". The policy learned which words refuse an answer, not which words allow one: a slot is a key multiplied with a word, so an unseen word is an unseen point whatever its key. The slot-key change of the encoder did not help.
- **A question form it never saw.** In the three arms with evidence, "What was the name of …?" passes 16 to 131 of 160 original-term pairs and the other three forms 144 to 160. The runs stop: no original-term run with the source present ended on another statement in those arms.
- **Longer contexts.** With eight statements about other roles inserted, the frozen arms pass 139 to 180 pairs and give a statement after removal in 762 to 971 runs. They were trained on one to five statements. See the post hoc run below.
- **Two roles WordNet holds to be one.** A [ledger](runs-posthoc/ledger-door-sense-s0.json) of the `door-sense` runs that gave a statement after removal: 62 of 64 and 61 of 63 are the doorkeeper trials whose session also holds a doorman. The two words share a noun sense, so the tie has the evidence the arm was given; the simulator counts the roles as distinct. E72 notes the same group. Outside it, 2 and 2 runs of 1,216.
- **Seeds.** `repo-word` moves by 102 pairs between two seeds, `door-sense` by 42. Two seeds do not give an interval.

## Post hoc: training on longer contexts

Added after the frozen runs were scored ([long.py](long.py)). `door-word` again, with each of the same 4,000 training sessions lengthened by zero to twelve statements about other training roles (1 to 17 statements per session).

| Test | Pair passes, of 1,280 | Original term, of 640 | Source present: another statement | Source removed: gives a statement |
|---|---:|---:|---:|---:|
| As it is, frozen `door-word` | 516 / 505 | 509 / 500 | 13 / 6 | 23 / 5 |
| As it is, lengthened training | 552 / 533 | 552 / 533 | 0 / 0 | 1 / 0 |
| Eight more statements, frozen `door-word` | 139 / 153 | 119 / 132 | 534 / 498 | 913 / 856 |
| Eight more statements, lengthened training | 507 / 501 | 507 / 501 | 4 / 10 | 16 / 40 |

The collapse under load came from the training lengths. The eight statements are drawn separately by the two scripts, so the two loaded rows are not the same sessions. Three controls got worse with the lengthened training: `correction` 24 and 20 of 40 (frozen: 34 and 36), `withdraw` 21 and 23 (35 and 38), and the question about the age 3 and 5 (27 and 30). The first two need the later of two mentions of one role, and such sessions stay at 12% of the training while the other mentions multiply; that may be the cause, and it was not tested. The third is unexplained.

## What changed since the first probe

The [first probe](first-probe/README.md) ended a run on the neighbouring nominal and found that binding the pair at depth 0 lifted the right source from 82% to 98% on a split of the E70 panel. Its training sessions asked for ties across two different words, as the E72 labels do. With solutions limited to ties that have evidence, and the end moved to the reached clause, the unchanged encoder does as well as the changed one. The first probe's conclusion about the pair at depth 0 does not carry over. Its other finding, that a call which takes only the answer cannot use the asked word on roles it never saw, was not tested again here.

## Ideas this leaves

1. **Selector, then check.** Let the door choose the statement and keep the written claim check of `session.py` on the reached clause. The check refuses the unseen hedge and the unseen verb; the door replaces the request and claim matching. Steps and gates: [HANDOFF.md](HANDOFF.md).
2. **Refusing unknown words without a lexicon.** In training, replace one word of the reached clause's own slots by a symbol never seen and give the question as the solution. The policy would then learn to accept only words it knows.
3. **Several questions in one turn.** One tie per interrogative clause, the run ending when each has its statement or its dead end. [E83](../e83_composition/README.md) composes effects in the same way.
4. **A second tie.** From the other nominal of the reached statement to a further mention, for the two-statement questions of [E46](../e46_proofs/README.md) that need no knowledge base ("Who admires a porcupine?").
5. **Speakers.** Every statement here is the user's. The speaker is in `dialog.turn`; whether a tie learns "my" said by one speaker against "your" said by the other is untested.
6. **Senses as evidence.** The 236 of 480 were learned from 16 training pairs of words that share a sense; more such pairs may raise it. A shared sense is evidence for one meaning of a word only, as the doorkeeper trials show.

## Reproduce

sop-wireVM on this branch, sop-llm-dataset at `a8797965` beside it (or `SOP_LLM_DATASET`), Python 3 with NumPy. No reader, Node or PyTorch is needed: every circuit is a stored rVSS reading. One run takes four to six minutes on one CPU core.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1
python -m unittest tests.test_doors tests.test_architecture
for arm in repo-word door-word door-sense door-label; do for seed in 0 1; do
  python -m experiments.doors.run test $arm $seed; done; done      # runs/<arm>-s<seed>.json
python -m experiments.doors.report                                  # results.json and the tables above
python -m experiments.doors.long 0; python -m experiments.doors.long 1          # post hoc, runs-posthoc/
python -m experiments.doors.ledger door-sense 0                     # post hoc, runs-posthoc/
```

`python -m experiments.doors.run dev <arm> <seed>` fits and scores sessions of the calibration roles only. The training sessions, the solutions and the split are in [data.py](data.py); nothing in it is seen by the model.
