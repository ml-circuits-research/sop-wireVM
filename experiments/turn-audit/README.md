# What happens if a turn starts from the correct world?

We compared the published 66-operation toolVSS and wireVSS policies with their own prior state and with the reference state at the start of each request.
In 120 ordinary test clarifications, neither policy could execute the correct choice on its own state. Restoring prior state yielded 11 strict successes for toolVSS and 14 for wireVSS.
The initial recording of people and the final selection both fail. Keep these measurements separate from model selection.

## Design

The policy still decides every operation and every argument within a request. An entry reset supplies only the committed world produced by the preceding reference requests. No current call, expected answer, transcript or future result goes to the model. We reuse the reader output saved with the data. Both policies run locally and offline. No weights change.

The comparison uses the original typed archives, the 66-operation menu with value observations, the common JS runtime and unchanged [strict effect scorer](../compare/scoring.mjs). It requires the correct resulting state **and** a successful response under the operation-specific rules. An earlier incorrect fact can invalidate a turn even when the reply is exactly right. A textual match alone cannot establish that the assistant answered from the right evidence.

On development, verified prior [autonomous traces](../references/report.py) supply the model’s own programs. Every row must match on source, session, turn, request text, target program, reference reply, state divergence, resulting effect, actual reply, executor refusal and strict outcome. We replay committed calls. Failed transactions leave the original state intact. For wireVSS only, the 12,783 initial turns in this comparison share the very same starting object. The reset arm reuses the already checked result there. toolVSS also recomputes first turns. Both models predict anew on all 7,821 continuations. A separate diagnostic executes the reference program on the model’s own differing state and records whether it runs, returns the exact text and satisfies the strict scorer.

An entry differs when the scorer’s effect differs. This covers the drawing, focus, pending choice, names, current facts, topic, outstanding question, clarification, entities and roles. Equality of those effects does not imply identical internal journals. A recovery means the committed effect equals the reference again on that turn. It does not erase previous errors.

## Development results

| Requests | Count | toolVSS own | toolVSS reset | wireVSS own | wireVSS reset |
|---|---:|---:|---:|---:|---:|
| All | 20,604 | 12,245 (59.43%) | 15,309 (74.30%) | 15,154 (73.55%) | 17,587 (85.36%) |
| Drawing | 11,506 | 7,373 (64.08%) | 8,583 (74.60%) | 9,582 (83.28%) | 10,342 (89.88%) |
| Dialogue | 8,197 | 4,235 (51.67%) | 5,961 (72.72%) | 4,682 (57.12%) | 6,355 (77.53%) |
| Capabilities supplement | 901 | 637 (70.70%) | 765 (84.91%) | 890 (98.78%) | 890 (98.78%) |
| First turns | 12,783 | 8,654 (67.70%) | 8,654 (67.70%) | 10,395 (81.32%) | 10,395 (81.32%) |
| Continuations | 7,821 | 3,591 (45.91%) | 6,655 (85.09%) | 4,759 (60.85%) | 7,192 (91.96%) |

The three domains partition the full set. The last two rows split that same set by position within the session.

| Paired outcomes and persistence | toolVSS | wireVSS |
|---|---:|---:|
| Both succeed | 12,245 | 15,154 |
| Only reset succeeds | 3,064 | 2,433 |
| Only own succeeds | 0 | 0 |
| Neither succeeds | 5,295 | 3,017 |
| Reset-only successes with identical text and both programs matching the reference | 1,964 | 1,281 |
| Turns starting with a different effect | 3,924 | 2,879 |
| Those turns still different after the model acts | 3,923 | 2,877 |
| Those turns restored by the model | 1 | 2 |
| Supplied reference program executes on a different effect | 3,740 | 2,696 |
| It produces exactly the expected text | 2,888 | 2,092 |
| Supplied program passes the strict effect scorer (text may vary) | 88 | 26 |

At least 64.1% of the toolVSS gains and 52.7% of the wireVSS gains under reset keep both the requested calls and the answer text identical. Counting those as new decisions learned by a policy would be misleading. The reset changes the starting world and the metric checks that entire world. A misplaced fact can cost every subsequent turn.

On multi-turn sessions the fully correct count stays 754/1,641 for toolVSS and 961/1,641 for wireVSS. A later reset cannot fix an already missed turn in that metric. In 853 and 663 sessions respectively the world differs before a later turn. A return to the exact state occurs in one and two of these sessions respectively.

See [development toolVSS](results/toolVSS-dev.json) and [development wireVSS](results/wireVSS-dev.json) for per-operation counts, per-turn position, components that differed and example continuations.

## The 120 ordinary test selections

This diagnostic uses the 120 ordinary sessions with a scored `tool.dialog-pick`, including 674 total turns to replay their context. Each contains a single choice. The separate 240-dialogue panel, parameter selection and training are outside this audit. We replay both policies from the beginning. Each selection is also probed in a separate transaction with the exact requested choice. That probe does not alter either rollout.

| Observation out of 120 | toolVSS own | wireVSS own | toolVSS reset | wireVSS reset |
|---|---:|---:|---:|---:|
| Value from the reader is an allowed argument | 120 | 120 | 120 | 120 |
| Open clarification and both candidates visible | 39 | 0 | 120 | 120 |
| Reference choice identifies one candidate in the executor | 0 | 0 | 120 | 120 |
| Policy proposes the pick operation first | 66 | 50 | 76 | 74 |
| Policy proposes the correct first call including the argument | 6 | 4 | 11 | 14 |
| Whole request succeeds under strict scoring | 0 | 0 | 11 | 14 |

In 81 toolVSS sessions no clarification was open. In the other 39 it showed two candidates, but the requested choice did not uniquely identify one. wireVSS had no open clarification in all 120 cases. There is a difference between a legal pointer to the spoken value, a displayed list of possibilities and a match the executor can actually use.

All first incorrect committed effects involved a request whose initial operation should have been `tool.frame-link`. toolVSS diverged on turn one in all 120. Its first call on that turn had the wrong role in 77, wrong role and kind in 27, or a different operation in 16. wireVSS first diverged on turn one in 90 and on turn two in 30. It picked the wrong kind and role in 109, the wrong kind alone in seven, and another operation in four. This describes mismatches on the first call of the turn. It does not attribute the entire outcome to a single argument.

In session `reference-test-4`, “My neighbor is based in Miami.” produced “Your based lives in Miami.” from wireVSS. The later “In which city does she live?” yielded “I don’t know that yet.” from its own world. From the correct world that question yielded “Which one do you mean?” On the preceding pronoun questions the restored world gives **120/120** strict successes for both models. On the subsequent selection the restored world still leaves many errors, as the table shows. These three stages test different abilities.

See [toolVSS](results/toolVSS-test.json) and [wireVSS](results/wireVSS-test.json) for the counts, examples and model hashes. The per-selection ledgers for [toolVSS](results/toolVSS-pick-cases.csv) and [wireVSS](results/wireVSS-pick-cases.csv) include all 120 session IDs. The source turn ID uses the dataset’s numbering. The first changed turn counts from one within each session.

## Reproduction

The audit reads the frozen comparison preview, prepared data and published autonomous development traces. Its only working files are in `$R/turn-audit`. Full per-turn logs remain outside Git. The aggregate input hashes use uncompressed JSONL and omit wall-clock measurements from the prior log digest.

```sh
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss R="$(realpath "$DR")/references-round"
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
# If the two prior traces are absent, reproduce them from the original frozen release.
# python -B experiments/references/report.py own
nice -n 15 python -B experiments/turn-audit/prepare.py
nice -n 15 node --v8-pool-size=1 experiments/turn-audit/replay.mjs toolVSS
nice -n 15 node --v8-pool-size=1 experiments/turn-audit/replay.mjs wireVSS --reuse-first
nice -n 15 python -B experiments/turn-audit/summary.py
nice -n 15 python -B -m unittest discover -s experiments/turn-audit -p test_summary.py
```

When a development run is interrupted between complete sessions, its partial output can be retained. Only resume after checking that the fixture, archive and code consuming those completed rows are unchanged. Pass the recorded SHA-256 of the partial JSONL as `--resume=<digest>` together with `dev`. The script checks the digest and matches every completed row against the input and the published run before proceeding.

Either replay command can take `dev` or `test` after the model to process only that split. The summary accepts the same split names. There is no GPU requirement.
