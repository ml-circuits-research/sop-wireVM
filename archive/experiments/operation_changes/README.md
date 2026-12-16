We tested whether a toolVSS argument scorer benefits from distinguishing prior inputs, service results and later user evidence.<br>
The expanded choices enabled 44.3 of 45.3 newly solved read-only test paths, with 10 previously solved paths lost. The extra coordinates alone had no clear effect on completion.<br>
Keep the previous policy. Wrong reads increased on both splits. The new scorer remains a research component.

# Interpreting arguments relative to the last call

[Protocol](protocol.md) · [Frozen choices](frozen.json) · [Scoring](score_changes.py) · [Paired results](results.json) · [Replay](replay.json) · [Availability by path](path-availability.json) · [Published records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/62f7018ad231eed375273d7eebb475505e49b052/dataset/toolVSS/DISCOURSE.md#interpreting-arguments-relative-to-the-last-call)

## Decision

The primary policy can propose reads and defer everything else. Completion requires the entire recorded sequence. Of 2,482 development and 4,201 test paths, 568 and 880 respectively require only reads. The reported error is the first wrong proposal on each path. Other failed paths stop on a missing call. Counts for new fits are means over three initializations.

| Priced reads, hidden system speech | Previous | Pooled | Relative | Relative minus previous, 95% interval |
|---|---:|---:|---:|---:|
| Development complete | 105 | 109.7 | 106.7 | +1.7 [−6.0, 9.7] |
| Development wrong reads | 593 | 660 | 671.7 | +78.7 [53.3, 104.3] |
| Development complete minus wrong reads | −488 | −550.3 | −565 | −77.0 [−106.7, −48.7] |
| Test complete | 191 | 222.3 | 226.3 | +35.3 [21.7, 49.3] |
| Test wrong reads | 721 | 871.7 | 867.7 | +146.7 [112.7, 181.0] |
| Test complete minus wrong reads | −530 | −649.3 | −641.3 | −111.3 [−149.3, −72.3] |

Neither split passes the predeclared net benefit rule. There were zero transaction proposals in this policy. On test, correct calls made before divergence rose from 1,906 to 2,119.3, and paths ending with a missed call fell from 3,289 to 3,107. Paths with multiple calls completed rose from 28 to 33.7 on test and 21 to 26.3 on development. Complete paths opening on unseen services went from 100 to 125 on test and 13 to 13.3 on development.

## What changed in the available routes?

Across all recorded prefixes with hidden system words, the exact operation appeared among the proposals on 3,278 → 3,954.7 → 4,008 of 7,666 development calls and 4,242 → 5,233.7 → 5,276.7 of 13,239 test calls. The order is previous, pooled and relative. On test the relative scorer adds 1,228 exact opportunities and loses 193.3. Availability for the first call rises from 2,236 to 2,534 and for later calls from 2,006 to 2,742.7.

The isolated effect of the 23 additional coordinates is **+53.3 [31.7, 75.0]** available calls on development and **+43.0 [15.0, 71.3]** on test. Their effect on read-only completions is −3.0 [−7.3, 1.3] and +4.0 [−1.3, 9.7]. The larger gain against the previous policy combines changes in available values and the scorer itself.

[Post-hoc attribution](path_availability.py) checks whether every required action was available on its recorded prefix. In the test read-only setting, the number of paths where this was possible rose from 286 to 358.3. Relative gained 45.3 completions including 44.3 that had previously been impossible. All 10 losses lacked at least one exact action in the new menu. On development, all 11.7 gains were newly possible, but seven of the ten losses still had every required action available. This calculation cannot isolate a causal effect of a particular feature. It identifies a constraint on the selector. Replacing one argument vector per method can remove a previously reachable route.

## Unrestricted diagnostic and review question

| All simulated proposals, hidden system speech | Previous | Pooled | Relative |
|---|---:|---:|---:|
| Development complete | 112 | 142.3 | 142.7 |
| Development wrong reads | 752 | 857.7 | 864.7 |
| Development wrong transactions | 37 | 75 | 76 |
| Test complete | 225 | 293.3 | 299 |
| Test complete with multiple calls | 33 | 62.3 | 63 |
| Test wrong reads | 983 | 1,195.3 | 1,180.7 |
| Test wrong transactions | 69 | 90.7 | 87 |

Relative preserves 212 of 225 test successes, gains 87, loses 13, and raises completions by 74 [55.7, 92.7]. Of the previous 43 premature transaction proposals, 34.3 recur, 6.7 are replaced by a correct wait, one becomes a wrong read and one is never reached. Another 15 premature transactions appear elsewhere, yielding 49.3 in total. On development the total rises from 26 to 59.3. There is no justification to use this to authorize transactions.

## Recorded speech and isolated social exposure

| Measure | Development previous | Pooled | Relative | Test previous | Pooled | Relative |
|---|---:|---:|---:|---:|---:|---:|
| Priced local exact | 280 | 281.3 | 288.3 | 215 | 225.7 | 229 |
| Priced local wrong | 182 | 190.7 | 184 | 301 | 274 | 277.3 |
| Priced local sequences | 45 | 38.7 | 41 | 44 | 53.3 | 51.3 |
| Priced complete paths | 106 | 106.3 | 107.3 | 209 | 248.7 | 255.7 |
| Unrestricted local exact | 1,305 | 1,163 | 1,106 | 1,349 | 1,097.3 | 1,088.3 |
| Unrestricted local wrong | 634 | 654 | 676 | 1,345 | 1,151 | 1,173.3 |
| Unrestricted local sequences | 432 | 364 | 322.7 | 402 | 354.7 | 339.7 |
| Unrestricted complete paths | 260 | 310.3 | 290.3 | 436 | 467.3 | 469.3 |

On 5,000 isolated SODA utterances, priced proposals were 82, 84 and 84.3. Unrestricted proposals were 176, 182.7 and 180.7. No transaction was proposed. The general candidate with 545 complete test paths on recorded history and the demo remain unchanged.

## What is being tested

A conversation with a service changes the frame in which a new utterance is interpreted. A value can be part of the last request, part of the service's answer, or newly mentioned by the user. Would preserving that distinction help a policy reach its goal? The [protocol](protocol.md) and [initial bound](bounds.json) were published before training. With methods and timing fixed, even perfect argument correction could raise the priced policy from 191 to at most 236 test completions. Only seven of these additional paths first fail at an argument after an earlier successful call. That is why assignment was changed **before** checking whether an operation is available.

Each candidate operation has one set of values per role. The original interpretation, including omissions, remains available. The [tool](../../wirevm/tools/operation_changes.py) adds alternatives from the [training phrase table](../answer_interpretation/tables.json), typed conversions, the last call's inputs and consistent outputs for the same service and role. A newly added non-unanimous result requires the value to occur in a user reading after that call. This check uses the same normalized name interpretation as the control. Earlier alternatives were kept, including their existing handling of results. The new extraction excludes bare agreement as evidence of a role. This does not certify consent or remove older language heuristics.

* **Previous** uses the archived assignments and selector.
* **Pooled** uses the larger sets and a shared scorer. It retains 97 coordinates, including the original support and recency features.
* **Relative** has the same inputs and parameters with 23 additional coordinates enabled. They place the argument, observation and user evidence relative to the last call. Pooled zeros precisely these coordinates. Both models select one alternative per role or leave it open on a tie.

The old selector always sees the same 25 inputs except for the completeness of each proposal. In the primary comparison it only proposes a read if it wins and twice its probability minus one exceeds the probability of waiting. A transaction always causes deferral in this variant. The unrestricted comparison allows transaction proposals in simulation. No service is contacted.

## Training and interpretation of the scores

The [training projection](training.json) uses all 50,623 calls in 16,142 dialogues. The 208,461 roles have 1,580,284 alternatives including empty choices. **23,876 supplied values were missing from the offers** and were trained as omissions. An omission therefore conflates a genuinely optional argument with a representation failure. No language model or new human labels were used. The expression table comes from the other dialogue half at training time and from the full training split for evaluation. Existing upstream models are only partially cross-fitted. Training uses spaCy-direct and the held runtime uses rVSS. Each [fit](fit.json) has 24,449 parameters and 2,376 updates across 12 passes. Each pair shares initialization and example order.

For a completed path every call, argument and pause must match through the end. We stop credit at the first discrepancy. A correct call earns the recorded result. The human utterances still come from a recorded dialogue, including replies to questions that the simulated policy may never have asked. This measures agreement with a logged action sequence. It cannot establish how a person would respond to an autonomous conversation. A read-only policy necessarily fails paths requiring a transaction.

The opportunity count instead covers **all** archived prefixes, including positions the agent could never reach after an earlier error. Each positive indicates that the method and every argument of the recorded call are available together. This is an upper bound on what a selector restricted to the menu could achieve. Local figures and the visible comparison use recorded system speech. Unseen refers to the first service ID being absent from the training catalogue. The two held panels have been inspected before. Intervals use 10,000 paired resamples of dialogues after averaging over three seeds. They do not account for reuse of panels or uncertainty from new training runs.

## Reproduction

From the repository root with the sibling dataset checkout, regenerate the statistics directly from the compressed ledgers.

~~~bash
source experiments/operation_changes/env.sh
python "$I/score_changes.py" --verify
python "$I/path_availability.py"
~~~

A full rebuild uses the [previous menus and training histories](../earned_operations/README.md#reproduction) and the [expression tables](../answer_interpretation/README.md). Set up the upstream caches first. Working files are stored under external-data. Only the training command needs CUDA.

~~~bash
source experiments/operation_changes/env.sh
python "$I/bounds.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$I/collect_changes.py"
env -u CUDA_VISIBLE_DEVICES python "$I/learn_changes.py"
python "$I/freeze_changes.py"
python "$I/score_changes.py"
python "$I/replay_changes.py"
~~~

The independent incremental replay verified 120,962 action decisions for the first seed of each new fit under both policies, counting repeated visits. Each comparison checks method and arguments or silence up to the first difference from the recorded action. All earlier decisions in the ledger match the previous control, step by step. Weights occupy 93,154–93,206 bytes per fit plus 38,095 bytes for the learned expression table, excluding the upstream runtime. The experimental weights stay in external storage.
