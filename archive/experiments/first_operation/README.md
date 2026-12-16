# Can toolVSS locate the destination before the first operation?

We trained two identical models to locate an operation in the full catalog, varying when the next recorded method supplied a target.<br>
Before the first call, test accuracy rose from 53.39% to 77.38%. Exact first operations with no earlier proposal went from 1,039 to 1,026 of 4,201.<br>
Keep the destination estimator for studying questions and evidence acquisition. The combined policy made more errors overall and stays offline.

[Pre-fit protocol](protocol.md) · [Training](fit.json) · [Frozen predictions](frozen.json) · [All outcomes](results.json) · [Missing evidence](bottleneck.json) · [Numeric ledgers and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/773b0cdf/dataset/toolVSS/DISCOURSE.md#choosing-a-destination-before-the-first-operation)

## What is learned

Training uses 16,142 Schema-Guided Dialogue conversations and all 164,982 user decisions. Every training dialogue includes a call. Only 2,631 require a call at the first user message. Immediate supervision teaches the identity of the destination on the 50,623 actual calls. Anticipation teaches the same target on 135,657 turns including earlier ones with a future call. The timing loss uses all decisions in both fits. A later recorded action is a noisy label of present intent when plans can change. No human annotations of intentions, slots or dialogue acts are used. The signals are taken from the simulated operation log.

The [catalog](../../wirevm/tools/open_catalog.py) represents each candidate through its public schema. Each message contributes VSA vectors of 1,024 lexical and 1,024 bound coordinates from syntax. [Shared weights](../../wirevm/tools/catalog_model.py) project these and the catalog to 64 coordinates. A causal GRU carries 96 coordinates across exchanges. The scoring model sees public contract properties and running lexical matches. A softmax ranks operations. Timing is the expectation of method-specific readiness under that distribution. Each fit has 227,074 parameters and uses the same starting weights and 1,524 updates. Different supervision masks make their training losses incomparable. The public training, development and test catalogs have 53, 30 and 38 methods respectively. Earlier calls are observable only after their recorded turn. Service identity at entry is never given.

We used spaCy-direct for training and rVSS on held-out prefixes. At the top-ranked method, the [frozen interpreter](../revisable_state/README.md) proposes values from typed evidence or prior text. Before entry it also projects waiting steps for diagnosis. An operation needs unique top rank, timing probability at least 0.5 and all mandatory fields. Exact recovery requires the recorded method, every required and optional argument and no extras. Proposals carry no execution rights. The evaluation uses prior recorded replies and results, so it measures interpretation of observed paths. An autonomous dialogue could follow a different path.

## What changed

| Outcome | Immediate | Anticipation | Change in percentage points, paired 95% interval |
|---|---:|---:|---:|
| Earlier than first call, development / 3,044 | 1,772 | 2,642 | +28.58 [26.38, 30.79] |
| Earlier than first call, test / 4,877 | 2,604 | 3,774 | +23.99 [22.09, 25.84] |
| Of those, service absent from training / 3,884 | 1,908 | 2,995 | +27.99 [25.75, 30.16] |
| Method at dialogue opening / 4,201 | 2,517 | 3,113 | +14.19 [12.57, 15.78] |
| Premature full proposals / 4,877 | 56 | 58 | +0.04 [−0.25, 0.34] |
| Right method and timing at first call / 4,201 | 2,923 | 3,027 | +2.48 [1.31, 3.64] |
| Exact first operation / 4,201 | 1,048 | 1,040 | −0.19 [−0.76, 0.38] |
| Wrong full proposal at first call / 4,201 | 895 | 819 | −1.81 [−2.50, −1.12] |
| Exact first operation with no prior proposal / 4,201 | 1,039 | 1,026 | −0.31 [−0.90, 0.26] |
| Exact later operation / 9,038 | 3,265 | 3,081 | −2.04 [−2.52, −1.55] |
| Exact across all recorded calls / 13,239 | 4,313 | 4,121 | −1.45 [−1.83, −1.08] |
| Incorrect proposals across all decisions / 42,297 | 3,863 | 3,998 | +0.32 [0.12, 0.52] |
| Of all decisions, incorrect transactional proposals / 42,297 | 1,191 | 1,196 | +0.01 [−0.09, 0.11] |

The primary measure counts user turns strictly before the first call. Multiple early turns can belong to one dialogue. An early step can be a confirmation even when all required information is already present. Except for the first row, these are test results. Intervals resample whole dialogues 10,000 times conditional on one seed. The splits have been used in earlier studies. A held-out service may share a domain with training. On development, exact first operations without earlier proposals went from 780 to 774 of 2,482. On the [separate isolated SODA panel](soda.json), complete proposals rose from 26 to 47 of 5,000, +0.42 points [0.14, 0.72] resampling panel entries. No transactional proposals occurred there. There is no target for those messages and no conversation history.

## What prevents action

At the first call on test, anticipation missed the service or method 780 times. Another 394 correct methods did not meet the timing requirement. Of the 3,027 remaining, at least one exact argument was unavailable for 1,856. The chooser lost 131 further operations and recovered 1,040. Immediate training left 1,192 calls reachable after timing and destination, versus 1,171 with anticipation. The gain in early orientation has no direct path to execution in this architecture. An early choice is never fed back as an observation and no clarification can be requested.

The [post-score audit](bottleneck.py) found 2,862 missing values in those 1,856 calls. Of them, 937 were dates, 907 categorical, 126 times and 892 other. Only 94 had the exact token sequence anywhere in the prefix, ignoring case and punctuation. This includes system text. It says little about whether the user conveyed the meaning in some other form. A lookup over more verbatim text alone cannot recover the other values. The breakdown in the file assigns a single cause per missing value in a fixed priority order. These are possible sources of evidence, with no credit assigned to hypothetical repairs.

Before the first call, on 3,774 correctly anticipated methods, the interpreter selected 3,160 values of which 2,572 agreed with the eventual operation. Of the 7,904 unassigned mandatory arguments, 2,925 first appeared literally in a later user message up to that operation. These are field occurrences at distinct decisions. Treating every empty coordinate as a question would conflate missing information, interpretation errors and changes of mind. The useful test is whether a question acquires information that changes a reachable outcome, with explicit accounting for unnecessary questions.

## Reproduction

Run from the repository root with the original archive, sibling dataset repository and [reader caches](../text_witnesses/README.md#reproduction). The last verification command needs only the versioned numerical ledgers and manifests. The [compressed destination model](../../models/toolVSS/destination.npz) uses the [source attribution and CC BY-SA 4.0 terms](https://github.com/ml-circuits-research/sop-llm-dataset/blob/773b0cdf/dataset/toolVSS/DISCOURSE.md). The [CPU check](replay.json) replays each prefix separately with this file. Operation and timing agreed with GPU batches on all 42,297 test and 5,000 isolated decisions. Two of 24,363 development decisions differed. The published scores use the frozen GPU choices. The public catalog, syntax reader and argument interpreter are separate.

```bash
source experiments/first_operation/env.sh
python "$ENTRY/panel.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$ENTRY/pack_catalog.py" train
python "$ENTRY/pack_catalog.py" dev test soda
CUDA_VISIBLE_DEVICES=0 python "$ENTRY/learn_catalog.py"
python "$ENTRY/freeze_catalog.py"
python "$ENTRY/score_catalog.py"
python "$ENTRY/bottleneck.py"
python "$ENTRY/replay_catalog.py"
python "$ENTRY/score_catalog.py" --verify
```

The external packed inputs and predictions are kept under `$ENTRYDATA`. For a fresh fit, keep separate records and versions if any hashes or predictions differ. The published model is the original anticipation fit.
