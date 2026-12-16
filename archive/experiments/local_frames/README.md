# Learning from the next observation

Two policies learned to earn real user utterances through structured questions. One learned from the immediate disclosure and the other from the eventual operation.<br>
They proposed 1,233 and 1,048 exact first operations on 4,201 test dialogues. Under original order and timing they obtained 1,195 and 1,038.<br>
Keep both offline. Backward credit mainly taught abstention. Surprise did not identify when to reorder questions.

[Protocol](protocol.md) · [Public view](../../wirevm/tools/acquisition.py) · [Private environment](arena.py) · [Fitting](fit.json) · [Frozen predictions](frozen.json) · [Live replay](replay.json) · [Outcome tables](results.json) · [Attention control](attention.json) · [Ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/6e307e67/dataset/toolVSS/DISCOURSE.md#local-question-trajectories-and-predictions)

## What the agent has to do

The [previous selector](../joint_transition/targets.json) learned 114,359 waits, 14,642 unavailable operations and 35,981 expressible operations. A question, a confirmation and an aside all received the same waiting target when no operation followed. The [system masking control](../language_core/README.md) retained just 18 of the 281 complete paths with several operations. The effect of asking was missing from the selector's training targets.

In this test the agent sees the opening utterance, its reading and public contracts. It can propose an operation from the current menu, request any unasked role of a nominated method or stop. Its local view contains the current bindings, evidence, previous questions and the utterances obtained so far. The binder gets the user words with blank intermediate system positions. Its assignments do not yet depend directly on which role was asked. The question history is visible through the available requests and aggregate indicators. Any field already requested is excluded from subsequent requests for that method.

The simulator knows the first logged method and arguments. It releases a whole recorded user utterance once if the agent asks about a role with a new, unique literal argument there. Both the method and field must agree. There is no automatic next turn. The simulator uses earlier system speech to exclude echoes. None of that speech, the target, the number of remaining answers or the simulator's extracted values is passed to the policy. A spelling can be incidental and an implicit answer can be missed. The user may have meant something else after a different question. The agent never contacts a service.

The ordinary result assumes these utterances can be supplied in a different order. The stricter result requires every pre-call follow-up in its original order and exact timing. Both require the entire method and argument dictionary. Both assumptions differ from an interactive test with a person. This study ends at the **first** operation. It cannot be compared numerically with the earlier 545 complete paths. The direct control applies the previous selector once at the opening, without the power to obtain replies.

## Training and checks

Training used the same 16,142 conversations with spaCy-direct. Evaluation used rVSS. The previous destination and binding models used the opposite fold when preparing the training views. Some earlier tables are shared. The system explored 36,943 positions including 20,801 supported transitions. It learned from two target definitions on identical public inputs. For an exact available operation both take it. Otherwise the immediate target rewards obtaining a new user observation. The path target rewards only requests with a route to an exact operation. Both abstain in the absence of a rewarded alternative. The learner sees no future observations at inference.

Each network has 23,106 parameters and a separate head for predicting whether another role changes. Training used the GB10, 12 passes, seed 731 and the same minibatches. The compressed weights are 88,787 and 88,804 bytes respectively, excluding the frozen tools. Rejected weights remain in external storage. A [sequential run](live.py) independently rebuilt only the positions actually reached. Its choices, released messages and correctness flags agreed exactly with the sealed position scores for all three policies on all panels.

| Outcome | Development direct | Immediate | Path | Test direct | Immediate | Path |
|---|---:|---:|---:|---:|---:|---:|
| Exact first operations | 332 | 787 | 611 | 557 | 1,233 | 1,048 |
| Exact, original order and timing | 327 | 739 | 601 | 556 | 1,195 | 1,038 |
| Exact on previously unseen service IDs | 162 | 339 | 277 | 230 | 497 | 360 |
| Exact after at least one request | 0 | 431 | 254 | 0 | 595 | 405 |
| Exact after at least two requests | 0 | 51 | 4 | 0 | 24 | 0 |
| Wrong proposals | 135 | 162 | 138 | 217 | 385 | 272 |
| Wrong transactional proposals | 0 | 3 | 2 | 0 | 1 | 0 |
| Ended at an unsupported request | 0 | 765 | 261 | 0 | 1,299 | 289 |
| Ended in abstention | 2,015 | 768 | 1,472 | 3,427 | 1,284 | 2,592 |

Test path credit gained 27 and lost 212 exact calls relative to immediate credit. The paired change was −4.40 percentage points with a 95% interval of [−5.09, −3.71]. Under the order check it was −3.74 [−4.40, −3.09]. Wrong proposals fell by 113, with 1,308 additional abstentions. Of 8,105 changed targets in training, **7,979** replaced a request by abstention. Only 126 retained a request while narrowing the alternatives. The inability of this simulator or binder to finish is weak evidence for the right thing to say next.

A perfect policy under the given menus could attain 1,116 exact operations on 2,482 development dialogues and 1,713 on 4,201 test dialogues. The strict bounds are 1,048 and 1,621. On test, 3,013 dialogues have a follow-up before the first call. Only 2,316 have a qualifying reply and 321 allow at least two earned replies under the available methods. Failure can reflect this restrictive simulator. An unreachable target provides no evidence that asking a different human question would fail.

The [isolated control](soda.json) contains 5,000 SODA messages. Direct, immediate and path proposed 199, 542 and 664 operations respectively. The new policies also attempted 1,857 and 58 questions. None of the proposed operations was transactional. The sample has no labels for service intent. The policy should not assume that every initial message opens a service task.

## Does surprise tell us when to reconsider?

The forecast concerns a change in another role of the requested method or disappearance of that method. On 3,880 supported test transitions the binary log loss was 0.698 for the constant training rate, 0.703 for immediate and 0.676 for path. On the 486 first replies obtained by the path policy it was 0.770 for the constant and 0.494 for path. The latter population is selected by the policy itself. A forecast can be informative without improving the next action.

The planned comparison required a second question on the same method with alternatives. Only two development dialogues and **zero test dialogues** qualified for the path learner. That test is inconclusive. In a [separate diagnostic specified afterwards](attention.md), we exposed supported replies even when the policy would have stopped. We tested only cases where another question can obtain an answer and at least two alternatives exist. We chose one eligible position per dialogue by hash. This uses knowledge of availability and cannot be scored as a policy.

| Test on 293 selected positions | Keep initial order | Reorder after surprise only | Always recompute | Recompute minus initial, percentage points with 95% interval |
|---|---:|---:|---:|---:|
| Immediate | 226 | 223 | 221 | −1.71 [−6.48, 3.07] |
| Path | 218 | 209 | 209 | −3.07 [−8.19, 2.05] |

For the immediate policy, 151 observations were unexpected. The additional gain from recomputing in the unexpected group compared to the expected group was −0.58 points [−10.31, 9.11]. For path it was −6.16 [−16.41, 4.05] on groups of 146 and 147. The event bundles different changes and says nothing about their relevance to the outstanding decision. These measurements give no support for using this particular surprise signal to trigger reordering. Uncertainty intervals resample whole dialogues 10,000 times. Panels were previously examined and the simulator is a hypothesis.

## Reproduction

Use the [parent setup](../language_core/README.md#reproducere) from the repository root. Verification reads the published numerical records. For a full rebuild, use the original caches and upstream weights. GPU arithmetic can vary by environment.

```bash
source experiments/local_frames/env.sh
python "$LCL/measure.py" --verify
python "$LCL/attention.py" --verify
```

```bash
source experiments/local_frames/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$LCL/collect.py" train
python "$LCL/collect.py" dev test soda
env -u CUDA_VISIBLE_DEVICES python "$LCL/teach.py"
python "$LCL/freeze.py"
python "$LCL/live.py"
python "$LCL/measure.py"
python "$LCL/attention.py"
```

## Could the question change the assignment?

The [follow-up audit](addresses.md) reconstructs each reachable position. The oracle can repair any previously requested role independently, including an empty one. It cannot change any other role or add a method. On training 19,813 of 20,801 individual replies already give the correct most recently requested value. On test that count is 3,297 of 3,880. One dialogue can yield several positions. The simulation is deliberately biased toward literal disclosures.

| Maximum attainable exact first operations | Training | Development | Test |
|---|---:|---:|---:|
| Current menus, any order | 7,658 | 1,116 | 1,713 |
| Also allow perfect assignment of requested roles | 7,728 | 1,193 | 1,781 |
| Current menus, full order and timing | 7,135 | 1,048 | 1,621 |
| Also allow perfect assignment of requested roles | 7,187 | 1,152 | 1,696 |

The last two rows measure a change in the available paths under ideal choices. The extra 75 on test are an increase in the ceiling. A new policy could also recover some already reachable paths. We did not train another pointer on this selective feedback. [Training](train-addresses.json) · [Development](dev-addresses.json) · [Test](test-addresses.json) · [Manifests](address-records.json).

```bash
source experiments/local_frames/env.sh
python "$LCL/address_counts.py" --verify
# To rebuild
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$LCL/addresses.py" train
python "$LCL/addresses.py" dev
python "$LCL/addresses.py" test
python "$LCL/address_counts.py"
```
