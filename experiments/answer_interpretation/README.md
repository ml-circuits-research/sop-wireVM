# Interpreting an answer from the question and the evidence

We tested whether the agent could learn equivalent expressions from the arguments of training calls.
Mean exact test paths requiring an exchange rose from 687.6 to 746.4 of 3,013. Mean wrong proposals across all 4,201 paths rose from 340.2 to 355.6.
Keep this as an offline result. It failed the rule against more wrong proposals.

[Design](protocol.md) · [Source diagnosis](../value_origin/README.md) · [Training](training.json) · [Fit](fit.json) · [Run digests](sealed.json) · [Policy results](results.json) · [Order control](order.json) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/eda209f9445a39d6ee9461c67b1872b06b9efbda/dataset/toolVSS)

## What changed

A question creates a local frame in which a phrase can stand for the value of a particular field. The agent can revise that field from the latest reply to its own request for it. It considers the current assignment, even if absent, public enumerations and the existing interpreters of dates, times, counts and stance. The full version adds an interpretation learned by counting which values occur in first calls after the phrase. The table cannot establish that a particular phrase caused an argument. Its entries compete against the existing decision. Only requested fields of read-only methods before any draft can be revised.

Across 16,142 training dialogues, the [final table](tables.json) retained 1,556 associations. The [first rule](initial-protocol.md) linked fragments of names to the whole name and dates to a particular calendar. The [amendment](protocol.md#training-only-amendment-before-fitting-or-scoring) followed inspection of training counts only. There was no fit or evaluation with the initial table. The final table still has incidental associations. Numeric features include earlier uses of a value with the same or related roles. A single 5,569-parameter network scores candidates without word identifiers. The table including usage counts takes 38,095 compressed bytes and the network 22,989 bytes on top of the original system.

Training used 10,377 field decisions with alternatives in 5,459 dialogues. The starting value was correct in 8,790. Among 1,365 possible corrections, 910 required the learned source. The other 222 cases had no correct alternative and target keeping the original choice. Each training dialogue is excluded from its own association table. The earlier observer uses the [parent procedure](../matched_interventions/README.md). No private INFORM annotations are inputs to the interpreter. The recorded questions and calls supply training supervision. These are demonstrations from a simulator.

## Through the first operation

Same five original action policies and single interpretation fit for all comparisons. Typed removes the learned phrase candidates at inference while retaining role statistics and the same network. Original bypasses the interpreter. The first choice was identical in every matched run. Later choices use only replies released by the [conditional environment](../independent_requests/protocol.md). The action policy is frozen, so it can act on newly complete assignments without having been retrained to assess the evidence for these changes.

| Outcome | Dev original | Dev typed | Dev full | Test original | Test typed | Test full |
|---|---:|---:|---:|---:|---:|---:|
| Strict exact after at least one exchange | 388 | 421.4 | 459.4 | 687.6 | 687.6 | 746.4 |
| All strict exact | 725 | 758.4 | 796.4 | 1,271 | 1,271 | 1,329.8 |
| Strict wrong proposal | 168.6 | 170 | 177.8 | 340.2 | 342.4 | 355.6 |
| Strict unknown continuation | 1,032.6 | 1,032.2 | 1,031.2 | 1,540.6 | 1,540.6 | 1,540 |
| Strict stop | 555.8 | 521.4 | 476.6 | 1,049.2 | 1,047 | 975.6 |
| Strict exact on unseen services | 283.6 | 283.8 | 297 | 439.4 | 439.4 | 487.4 |
| Strict exact on long paths | 14.2 | 15.6 | 17.8 | 8.8 | 8.8 | 11.4 |
| Exact allowing alternatives in both reply orders | 784 | 830 | 901 | 1,327.2 | 1,327.8 | 1,421.6 |
| Same, long paths with two or more actual interventions | 23 | 24.6 | 33.8 | 16.8 | 16.8 | 25.2 |
| Wrong allowing alternatives in original order | 176.6 | 179.2 | 191 | 353.4 | 355.8 | 382.4 |
| Wrong allowing alternatives in reverse order | 178.8 | 181.4 | 194.2 | 352.4 | 354.8 | 379.2 |

Development and test comprise 2,482 and 4,201 dialogues. Of these, 1,884 and 3,013 require an intervention, 769 and 1,254 require at least two, and 1,141 and 3,027 involve unseen services. Strict evaluation stops credit at the first departure from the recorded exchanges. For alternatives, the checker can replay whole independent replies to combined or reordered requests. A different response from a person could invalidate this assumption. There is no live service execution, subsequent call or evaluation of prose. On 5,000 isolated SODA messages all variants contacted a service or asked a service question 2,570.4 times on average, including 530 immediate operations.

The primary gain is +3.79 percentage points on development [2.98, 4.63] and +1.95 on test [1.51, 2.42]. Strict wrong proposals rise by +0.37 points on test [0.20, 0.55]. On unseen services strict exact gains +1.59 [1.18, 2.01]. These are 95% paired bootstrap intervals across dialogues, with 10,000 resamples keeping the five policies together. Panels have been used in previous research. The intervals exclude uncertainty from choosing the design or fitting the interpreter again.

### Where the errors enter

The following post-run counts sum the five paired test runs. Repeated observations of one dialogue are dependent. Rows denote the original outcome and columns the new outcome. See the historical matrix under transitions in [results](results.json).

| Strict outcome | Stop | Unknown | Wrong | Exact |
|---|---:|---:|---:|---:|
| Stop | 4,873 | 3 | 82 | 288 |
| Unknown | 5 | 7,697 | 0 | 1 |
| Wrong | 0 | 0 | 1,696 | 5 |
| Exact | 0 | 0 | 0 | 6,355 |

All additional wrong proposals come from previous stops. This does not identify which argument was wrong. A correct correction to one field could enable an operation with a different bad field. A useful next test is whether evidence for the whole operation can distinguish these two outcomes before the proposal.

## Supplied questions

We forced the same independent questions in two orders before a read-only operation. All responses were supplied. The assignment had to match every argument of the intended method. No credit is earned for choosing a question or method.

| Measure | Dev original | Dev typed | Dev full | Test original | Test typed | Test full |
|---|---:|---:|---:|---:|---:|---:|
| Exact in recorded order | 128 | 146 | 234 | 115 | 134 | 225 |
| Exact in reverse order | 132 | 152 | 240 | 116 | 136 | 237 |
| Exact in both | 101 | 120 | 211 | 82 | 103 | 172 |
| Different assignments when comparable | 71 | 72 | 58 | 157 | 147 | 196 |

There are 343 development paths and 520 test paths. Method nominations were comparable in 334 and 485 respectively. In recorded test order the full treatment corrected 206 roles, damaged four correct roles and changed ten incorrect assignments to different incorrect assignments. More pairs now succeed in both orders, yet overall disagreement also increases on test. We cannot conclude that the representation is order invariant.

## Reproduction

Use the [parent environment and five original policies](../independent_requests/README.md). Verify the published ledgers, reconstruct the trajectories, and check the stored digests with the following commands.

```bash
source experiments/answer_interpretation/env.sh
python "$VE/audit_values.py" --verify
python "$VT/learn_meaning.py" verify
python "$VT/grade_meaning.py" --verify
python "$VT/order_meaning.py" --verify
```

To rebuild from the external parent products and training archive, use the following commands in the original numerical environment. Features, cached readings, fitted weights and the table are external research products.

```bash
source experiments/answer_interpretation/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$VT/build_translations.py" --verify-initial
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$VT/build_translations.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$VT/learn_meaning.py" build
env -u CUDA_VISIBLE_DEVICES python "$VT/learn_meaning.py" fit
python "$VT/interpret_run.py"
python "$VT/grade_meaning.py"
python "$VT/order_meaning.py"
```

## What the agent proposed where it previously stopped

This [post-run audit](stops.json) replays the stop and the new proposal with the original five policies, verifies both choices against the sealed paths and reconstructs the changed fields of the actual proposed method. Only then does the checker compare the proposal with the first reference call. It checks timing before comparing values. Rows are mutually exclusive within each panel.

| Strict stop became | Development runs | Development dialogues | Test runs | Test dialogues |
|---|---:|---:|---:|---:|
| Exact | 350 | 87 | 288 | 73 |
| Too early | 5 | 1 | 5 | 1 |
| Wrong only in revised fields | 0 | 0 | 33 | 7 |
| Wrong only in untouched fields | 43 | 10 | 29 | 9 |
| Wrong in both | 0 | 0 | 15 | 5 |

The exact and wrong subsets count a dialogue when the transition occurs under at least one policy. Of the 73 test dialogues that gain an exact operation, 35 gain it under all five policies. Of the 22 with a new wrong operation, ten show it under all five. This selected subset excludes old proposals and other transitions. Repeated runs of a dialogue provide no additional independent observations.

On test 48 of the 82 new errors involve a revised field and 44 involve an untouched error outside the fields requested for that service. Fifteen involve both. No new error in this subset damaged a previously correct assignment to a revised field on the matching method. Filling an empty slot with an incorrect value can still make the proposal wrong. All 288 test successes from a prior stop have at least one change supported only by a learned association. Every changed value in those successes had appeared among training call arguments.

These 73 successes span eight services but only 23 distinct combinations of revised values, ignoring role and order. The most common combination occurs in 14 dialogues. The five most common cover 46. Cross-service gains can therefore coexist with reuse of a small learned vocabulary. [Replay ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/tree/d4a273a2defaa74f0efb68a4db6838bb7b2ad485/dataset/toolVSS).

Recreate with the parent policies and cached observations, or verify the ledger against the paired trajectories with the second Python command alone.

```bash
source experiments/answer_interpretation/env.sh
python "$VT/audit_stops.py"
python "$VT/audit_stops.py" --verify
```
