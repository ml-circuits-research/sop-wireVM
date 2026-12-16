# Which replies can the agent actually elicit?

We trained toolVSS to reproduce each structured intervention from the opening to the first operation, releasing the next user message only on an exact match.<br>
Explicit memory improved complete test paths requiring a question or confirmation from 630 to 689 of 3,013. With at least two interventions, the result was 5 to 9 of 1,254.<br>
Keep the state representation for research. Wrong proposals increased, and the policy tries to initiate service contact on over half of the isolated social inputs. No deployment.

[Protocol](protocol.md) · [Public tool](../../wirevm/tools/intervention.py) · [Private checker](archive.py) · [Training](fit.json) · [Sealed decisions](frozen.json) · [Sequential replay](sequential.json) · [Results](results.json) · [Exchange control](exchange.json) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/51156b3de379a89f5c7c90ce14b4f88ab98af01c/dataset/toolVSS/DISCOURSE.md#exact-intervention-paths)

## What the policy is allowed to see

The [SGD authors](https://arxiv.org/pdf/1909.05855) describe how simulated actions were paraphrased into natural language. Here system actions supply demonstration targets during training and support checks during evaluation. Training and sequential replay discard all user annotations. The model sees the public contracts, user readings and its own actions. At no time does it receive the recorded system wording. The [prior hidden comparison](../observed_history/README.md) supplied user turns after a silent step. This test requires an action that can account for each additional observation.

Before the first service call, the training archive contains 19,887 requests for information and 3,310 requests for confirmation. Each request asks about one to three fields. A choice of fields is unordered. A request carrying examples cannot be reproduced by the current plain question. A confirmation needs an unambiguous public transaction and the complete dictionary presented. A partial change in a later confirmation may fail this requirement. The policy can propose a transaction only for a draft it has just presented, with the same contract and arguments. That is a structural requirement. It cannot establish the user's consent or authorize execution.

Support ends at the first differing action. Even a sensible alternative question has an unknown continuation. We never infer refusal or invent a user response. An exact path requires the original intervention sequence and the exact first service call, including optional arguments. Neither rendering nor the rest of the conversation is measured. The score cannot be compared with the 160 complete dialogues under the different hidden replay.

## Opportunity before training

| Episodes | Training | Development | Test |
|---|---:|---:|---:|
| All | 16,142 | 2,482 | 4,201 |
| Attainable through first call | 9,148 | 1,236 | 1,858 |
| Require at least one intervention | 13,511 | 1,884 | 3,013 |
| Attainable within this subset | 6,829 | 756 | 1,043 |
| Require at least two interventions | 6,274 | 769 | 1,254 |
| Attainable within this subset | 2,022 | 198 | 150 |

Even with ideal selection the first unsupported step on test was an unavailable operation in 1,552 dialogues, an unavailable confirmation in 333, a request with examples in 325 and an unavailable plain request in 133. [Development](dev.json) · [Test](test.json) · [Training](train.json). An unavailable next action ends a demonstration and supplies a stop target, which can teach conservatism. A single correct path through a menu gives no evidence that the other choices would fail for a real person.

## Results

Two scorers received the same 34,103 positions across all 16,142 training dialogues. Of these, 27,109 had a supported demonstration and 6,994 ended outside support. The parent models were partially cross-fitted. The input reader was spaCy-direct for training and rVSS for evaluation. Both scorers reuse the 25,218-parameter acquisition network with the same seed and 12 passes on the GB10. Only the action score is trained. The auxiliary forecast output is unused. After 119 shared features, 14 encode earlier questions or confirmations and their overlap with current requirements and bindings. The control masks these during fitting and inference. Both models retain the same legal choices, including the draft restriction. The third column masks the history of interventions at inference on the memory model.

| Test outcome | Without | Memory | Removed after training |
|---|---:|---:|---:|
| Matched first operation through every preceding step / 4,201 | 1,188 | 1,256 | 780 |
| No prior intervention / 1,188 | 558 | 567 | 567 |
| At least one intervention / 3,013 | 630 | 689 | 213 |
| At least two / 1,254 | 5 | 9 | 0 |
| Service absent from training / 3,027 | 369 | 429 | 248 |
| Reached the first follow-up / 3,013 | 1,162 | 1,189 | 1,189 |
| Reached the second follow-up / 1,254 | 19 | 35 | 0 |
| Matched at least one confirmation draft | 22 | 17 | 0 |
| Matched transactional operation | 10 | 8 | 0 |
| Wrong operation | 291 | 317 | 231 |
| Different intervention with unknown continuation | 1,492 | 1,498 | 1,466 |
| Stopped | 1,230 | 1,130 | 1,724 |
| Service question on 5,000 isolated SODA messages | 1,526 | 2,058 | 2,058 |
| Operation proposed on those messages | 598 | 669 | 669 |

On the primary test subset, four paths were gained and none lost. The paired change is +0.32 percentage points [0.08, 0.64]. On development, 10 became 12 of 769, +0.26 [−0.26, 0.78]. The direction meets the predeclared condition, with very few successes. Among those requiring at least one intervention, test gained 70 and lost 11, +1.96 [1.39, 2.56]. Development went from 350 to 373, +1.22 [0.58, 1.86]. All test paths together gained 102 and lost 34. Wrong operations rose by 26, +0.62 [0.12, 1.14]. On development, all initial paths increased from 693 to 704 and wrong proposals rose from 166 to 170. No wrong transactional proposal was reached on either panel. Exposure to actual transactions is very low. No service was contacted.

The first two questions are a bottleneck. Of 1,254 test episodes requiring at least two interventions, only 111 reached the first follow-up with memory, 35 reached the second and nine reached the correct first operation. These figures include unknown alternative paths. An isolated message prompted some service contact 2,727 times out of 5,000 with memory. SODA provides no service intent labels. Exposure is a warning about applying a service-only policy to general conversation.

## Where can a perfect choice help?

The [prefix control](prefix_control.json) reuses the frozen choices computed on each supported historical prefix. It allows a private checker to choose the exact recorded action only where that action exists in the menu. Every remaining choice must independently match. A replay with a supplied opening includes the actual reply that the recorded opening elicited. An unsupported action still stops the trajectory. The population always includes all dialogues requiring at least two interventions.

| Who chooses the next action | Development / 769 | Test / 1,254 |
|---|---:|---:|
| Policy throughout | 12 | 9 |
| Checker only at the opening | 121 | 81 |
| Checker throughout the interventions, policy at the operation | 190 | 133 |
| Policy throughout the interventions, checker only at the operation | 12 | 10 |
| Checker throughout | 198 | 150 |

The opening accounts for 72 recoverable test paths with all later decisions fixed. Perfect operation selection alone recovers one. A larger obstacle remains outside selection. In 588 test dialogues the first unavailable action was a question or confirmation, and in 516 it was the operation. These are mutually exclusive first failures under perfect selection. The historical sequence is one possible path. This control cannot distinguish a bad opening from an equally useful alternative absent from the record.

## Does the identity of the question matter?

[After scoring](exchange.md), we paired dialogues whose first questions were different, belonged to the same service and asked for the same number of fields. Each question had to be offered at both openings. We exchanged the remembered questions while keeping all words, choices and non-memory features fixed. This is a corruption control. We make no claim about the actual reply to a different question.

On 70 test pairs, 41 of 140 decisions changed. With the correct memory 44 decisions matched, versus 32 after exchange. The difference was +8.57 points [3.57, 14.29]. On 54 development pairs the figures were 49 and 44 of 108, +4.63 [−0.93, 10.19]. On test, six pairs matched both ways with the original memories and four with exchanged memories. Most of the gain came from choosing another question (18 versus 9 of 41), with 26 versus 23 of 99 subsequent operations. Most eligible dialogues could not be paired. The primary intervals resample whole dialogues, and the exchange intervals resample disjoint pairs, each with 10,000 draws. Single-seed estimates on repeatedly inspected panels remain exploratory.

## An alternative question is not necessarily irrelevant

The [opening audit](ordering.md) compares the first chosen field set with the **union** of recorded requests for the same service before the first operation. It uses future information for diagnosis only. The [numerical record](ordering.json) and [ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/fb9b6291/dataset/toolVSS/DISCOURSE.md#exact-intervention-paths) preserve the categories separately.

| First step with memory in episodes requiring several interventions | Development | Test |
|---|---:|---:|
| Exact | 60 | 111 |
| Same fields but missing the examples | 0 | 9 |
| Strict subset of the first request | 16 | 25 |
| Only recorded fields, including at least one requested later | 439 | 470 |
| Overlap plus at least one other field | 73 | 121 |
| No overlap in the same service | 3 | 23 |
| Question about a different service | 56 | 205 |
| Other intervention kind | 0 | 5 |
| Premature operation | 2 | 16 |
| Stopped | 120 | 269 |
| Total | 769 | 1,254 |

The policy often combines fields that the demonstration gathers over several exchanges. A field asked later could depend on a condition that was unknown at the opening. These counts do not establish the usefulness of the earlier question. A test of alternative orders needs an environment with known response rules. It must keep the strict replay separate.

## Can independent records answer those alternative questions?

This [retrospective check](evidence.md) uses a **privileged field index** from the simulator's user actions after all decisions were frozen. The checker can inspect the actual later disclosures before the first call. It accepts only literal, unrepeated values supported by the user's reading and assigns them to the fields identified by the simulator. It excludes mixed replies, hints and disclosures after a confirmation. See [results](evidence.json), [checker](disclosure_check.py) and [records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/ec7f3a46/dataset/toolVSS/DISCOURSE.md#exact-intervention-paths).

| Alternative opening | Development | Test |
|---|---:|---:|
| Only recorded fields, including a later one | 439 | 470 |
| All requested fields have qualifying records | 28 | 26 |
| Of those, records span multiple replies | 24 | 18 |
| All records available and one nominated read-only destination | 21 | 18 |
| Exact draft before adding those records | 0 | 0 |
| Exact draft after adding those records | 13 | 12 |
| Wrong complete draft after adding those records | 6 | 2 |
| Incomplete or conflicting draft after adding those records | 2 | 4 |

All 12 exact test drafts combined records from multiple replies. On the 18 comparable test cases, reversing the record order preserved the result. Dropping any contributing turn prevented a full answer by construction. These controls check the assembly procedure. They cannot tell whether the user would have supplied the same information earlier. The 444 test openings without full evidence include unavailable and excluded values. The check adds **zero** successes to the trajectory score. Its limited coverage gives little basis for using literal replay to evaluate alternative routes.

## Does a question help locate the answer?

[Follow-up report and commands](replies.md). Changing how values are assigned made 261 longer test paths attainable compared with 150. The frozen policy reached only seven of them. Two learned variants completed the same 724 paths requiring an intervention, and both increased wrong proposals. Keep the earlier policy.

## Reproduction

Use the [previous setup](../observed_history/README.md#reproduction) and the sibling dataset. The verification commands reconstruct the metrics and check the hash of every sequence of reached decisions against the separate live replay. Rebuilding requires the external input caches and parent weights. The two experimental weights are 96,740 and 96,867 bytes compressed. They stay in external storage.

```bash
source experiments/matched_interventions/env.sh
python "$EM/score_actions.py" --verify
python "$EM/prefix_control.py" --verify
python "$EM/exchange.py" --verify
python "$EM/ordering.py" --verify
python "$EM/disclosure_check.py" --verify
```

```bash
source experiments/matched_interventions/env.sh
python "$EM/collect_actions.py" dev test soda
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$EM/collect_actions.py" train
env -u CUDA_VISIBLE_DEVICES python "$EM/fit_actions.py"
python "$EM/freeze_actions.py"
python "$EM/sequential.py"
python "$EM/score_actions.py"
python "$EM/prefix_control.py"
python "$EM/exchange.py"
python "$EM/ordering.py"
python "$EM/disclosure_check.py"
```
