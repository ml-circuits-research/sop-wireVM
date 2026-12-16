# Does the operation need this observation?

A common scorer judged whole operations with and without newly quoted values.<br>
Allowing quotes recovered 31 exact test calls and added 14 wrong ones with the same scorer. Against the previous complete pipeline, it added 31 exact and 35 wrong.<br>
Keep this offline. Even perfect selection among these variants could recover only 53 additional exact test calls beyond the unfiltered parent.

[Protocol fixed before training](protocol.md) · [Dialogue partitions](partitions.json) · [Fit](fit.json) · [Frozen predictions](frozen.json) · [Results and intervals](results.json) · [Paired numeric records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/7002eb64/dataset/toolVSS/DISCOURSE.md#choosing-a-whole-assignment)

## What was learned

The [movement](../trajectory/README.md), [typed bindings](../role_transfer/README.md) and [source pointer](../text_witnesses/README.md) that propose edits for a training dialogue were each fitted on the opposite half. On the training side each method selected by the movement model can have zero or more complete variants. All retain the currently bound values. A missing compulsory argument requires a quote. The model considers all subsets of the remaining available quotes. Each source is an address in a current or earlier message. The next recorded call labels a variant positive only on agreement of the method and the entire argument map. The same principle rejects false activations.

There were 19,152 selected movements in training, 17,766 complete variants and 10,717 exact variants. Only 288 complete variants had an addition and only 125 of these were exact. The complete set of 50,623 observed training calls taught the inference pointer. The checker sees much less evidence about editing. It uses 207 numeric features and 80 trees compressed into 25,249 bytes. No pretrained language model, human judgments or next replies enter the decision. Training used spaCy-direct, with the updated clock reading for the pointer. Evaluation used rVSS. Both populations have been inspected previously.

## Recorded decisions

The scorer compares each complete variant to the estimated probability of matching the entire call. Equal scores favor fewer edits, with unresolved equal-size ties withheld. The checked rows require at least 0.5. The new checker sees the same pointer evidence on the unchanged parent in both conditions. Only the availability of alternative assignments changes. The previous checker uses its original features.

| Population and policy | Exact local calls | Wrong proposals | Of which transactional | Entire sequences exact |
|---|---:|---:|---:|---:|
| Development, unfiltered parent | 1,438 | 960 | 376 | 533 |
| Development, add every quote | 1,466 | 991 | 408 | 551 |
| Development, select edits without cutoff | 1,478 | 979 | 406 | 555 |
| Development, previous checker | 1,347 | 182 | 105 | 497 |
| Development, new checker without edits | 1,349 | 180 | 110 | 501 |
| Development, new checker with edits | 1,372 | 186 | 119 | 513 |
| Test, unfiltered parent | 1,609 | 1,362 | 692 | 568 |
| Test, add every quote | 1,601 | 1,452 | 778 | 559 |
| Test, select edits without cutoff | 1,649 | 1,402 | 736 | 592 |
| Test, previous checker | 1,411 | 261 | 180 | 477 |
| Test, new checker without edits | 1,411 | 282 | 199 | 470 |
| Test, new checker with edits | 1,442 | 296 | 210 | 488 |

Denominators for development and test respectively are 2,770 and 3,678 logged local operations, 18,837 and 33,219 decisions overall and 1,883 and 2,594 conversations containing a local operation. Errors include proposals on turns without an operation and on turns leaving the service. Sequence success requires the exact proposal for every local operation and the recorded direction for every other decision. Every turn receives the actual previous calls, results and messages from the archive. Nothing was executed externally. Autonomous completion and chat fluency remain unmeasured.

## What changed

The primary score assigns +1 for an exact proposal, −1 for a wrong proposal and zero for abstention. Reported differences are points per 100 eligible turns, with 95% paired intervals from 10,000 whole-dialogue resamples at one initialization.

| Comparison with the checked edit policy | Development | Test |
|---|---:|---:|
| Gain over the same scorer without edits | +0.090 [0.027, 0.158] | +0.051 [0.009, 0.094] |
| Gain over the previous checked pipeline | +0.111 [−0.011, 0.235] | −0.012 [−0.100, 0.078] |

With the new checker held fixed, permitting edits recovered 23 and 31 previously missed calls with no losses of exact calls. It also introduced 9 and 15 errors and removed 3 and 1. Exact sequences increased by 12 and 18. With the previous checker as the reference, test gained 61 exact calls and lost 30. Errors rose by 35, including 30 additional transactional errors. The latter cost may outweigh a correct operation in an actual deployment.

Of 46 accepted edited proposals on test, 31 were exact. The selected edits included 33 correct required fields, ten wrong values and two fields on a wrong method. Only four optional edits passed, two correct and two unrequested. The previous automatic approach proposed 99 unrequested optional values including incomplete operations. The small count after selection mainly reflects how rarely optional fields are accepted.

## Where the correct operation is missing

This additional diagnostic uses targets **after** freezing. A perfect choice still requires the right method, a compatible set of inherited assignments and all remaining arguments available among the offered quotes. The mutually exclusive decomposition checks these conditions in that order.

| First barrier | Development | Test |
|---|---:|---:|
| Wrong movement | 216 | 602 |
| Incorrect or extra assignment already fixed | 585 | 608 |
| Missing evidence among available additions | 484 | 806 |
| Exact variant available | 1,485 | 1,662 |

The unfiltered scorer already picks 1,649 of the 1,662 possible exact variants on test. Only 13 more could be won by ranking these variants perfectly. A richer set of hypotheses must allow earlier assignments to be revised and missing values to be reached. This bound applies to exact recovery only. Rejecting wrong proposals can still improve precision.

## Reproduction

Start from the [pointer](../text_witnesses/README.md) and [cross-fitted predictors](../obligations/README.md). The fit interpreter needs PyTorch and scikit-learn. The last verification reconstructs the metrics from the dataset repository without the raw archive or fitted checkpoints.

```bash
source experiments/operation_choice/env.sh
CUDA_VISIBLE_DEVICES=0 python "$L/partition.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$B/direct-cache" OMP_NUM_THREADS=5 python "$L/fit_choices.py" fit
CUDA_VISIBLE_DEVICES=0 python "$L/fit_choices.py" freeze
python "$L/score_choices.py"
python "$L/score_choices.py" --verify
```
