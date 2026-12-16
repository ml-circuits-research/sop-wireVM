# Which coordinate will the next user message supply?

We trained toolVSS to anticipate a new literal argument from an observed dialogue and a predicted destination.<br>
On 1,894 eligible test steps, correct predictions rose from 836 to 1,004. Redundant coordinates fell from 172 to 49.<br>
Keep the learned ranking for research. Issuing every ranked question would expose 3,624 of 5,000 isolated SODA messages to a service question.

[Protocol committed before fitting](protocol.md) · [Training inputs](train.json) · [Fit and frozen rankings](fit.json) · [Results](results.json) · [Exchange control](exchange.json) · [CSV ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/574bd63b/dataset/toolVSS/DISCOURSE.md#anticipating-the-next-explicit-user-disclosure)

## What the test establishes

A schedule knows the public operation, the order of its required fields and the step in the conversation. Its competitor also sees what both parties have said. Both receive the same destination and timing estimate from the [frozen first-operation model](../first_operation/README.md). Even the schedule therefore depends on the dialogue indirectly. We change what the ranker knows *within* a proposed destination.

On each decision before a recorded first operation, identify mandatory fields whose eventual canonical values first occur in the next user utterance. Require a distinct token sequence among that operation's arguments. Exclude values already present in any message including the intervening system prompt. Previously stated fields require a literal match in user speech through the current turn. Matching ignores case and punctuation. A repeated use of the same value can mean something else. A paraphrase, relative date or other implicit value can go undetected.

The two 124,370-parameter networks share initialization and see 23,149 pre-call positions with complete mandatory contracts and at least one required role. Eighteen training dialogues have an incomplete first operation. There are 10,016 training positions with two or more required roles and a new literal disclosure. Earlier occurrences and new disclosures supply two binary targets per field. A ranking term rewards the total probability assigned to the next set when that set is observable. Both models use the last of twelve passes. The prefix representation contains the current syntax point, separate normalized sums for earlier user and system points, and lexical overlap with public field descriptors and possible values. Both receive field position and public structure. No operation-specific parameters, text generation, or manual dialogue labels.

We freeze the ranked choices before joining future utterances and operations on development, test and the isolated panel. A match requires the correct service and method from the full catalog, a wait decision, and the top candidate among the new fields. A wait decision alone cannot score. Ties yield no choice. For wrong methods the field comparison is undefined and counts as a miss. The primary denominator excludes steps with no observable next value and operations with fewer than two required fields. It is a retrospective subset. It cannot be used to decide when to ask.

## Measured effects

| Measure | Schedule | With dialogue | Paired change in percentage points, 95% interval |
|---|---:|---:|---:|
| Main outcome, development / 1,433 | 858 | 945 | +6.07 [4.16, 7.98] |
| Main outcome, test / 1,894 | 836 | 1,004 | +8.87 [7.29, 10.49] |
| Test on services absent from training / 1,745 | 793 | 960 | +9.57 [7.91, 11.29] |
| Test with a previously stated role / 693 | 223 | 353 | +18.76 [15.62, 21.95] |
| Repeats among those 693 | 172 | 49 | −17.75 [−21.07, −14.48] |
| Repeats on all pre-call steps / 4,877 | 760 | 476 | −5.82 [−6.74, −4.90] |
| Every eligible step in a dialogue with several / 338 | 1 | 61 | +17.75 [13.70, 22.10] |
| Both sides of matched test pairs / 449 | 0 | 81 | +18.04 [14.48, 21.60] |

The first seven rows resample whole conversations 10,000 times. The last resamples disjoint pairs. Intervals are conditional on a single training seed and these previously studied populations. A different service name can still correspond to a familiar domain. There are 1,418 correct destinations on the 1,894 test positions. Timing permits a choice on 1,304 of those. The ranker gains 168 hits within that same set. Across all primary decisions, both arms chose a role on the wrong destination 381 times and withheld a choice 209 times.

**Is it following the observed dialogue?** For each matched pair, the real operation and step are identical but the sets of next fields are disjoint. A fixed order must fail on at least one side. Zero for the schedule is guaranteed by construction. The [additional check after scoring](exchange.py) retains the 247 pairs where both destinations were correct and both rankings available. Interchanging the two model decisions preserves which fields it preferred in aggregate. Joint success fell from 81 to 9, a paired difference of 29.15 points [22.67, 35.63] in favor of the original alignment. On development, 75 versus 13 of 213. The improvement in single-step hits spans 14 of 17 test methods, with two losses and one tie. Omitting the largest contributor still leaves 125 additional hits across 1,768 positions.

**Can this ask questions in chat?** When ranking whenever a predicted method has at least two required fields and timing says wait, both arms produce a candidate at 372 of 4,201 first-call positions, and at 3,624 of 5,000 isolated SODA inputs. This last group lacks intent labels. The high exposure is what an unconditional deployment would do. The current model can rank a coordinate within a putative task. It needs a separate decision about whether the task is active and whether asking would improve the outcome over interpreting the current evidence. The original system question is hidden at inference. We cannot establish what the user would have said after a different question. No messages or service calls were sent.

## Replay and reproduction

The [CPU inspector](../../wirevm/tools/disclosure.py) takes only the public catalog and a sequence of alternating syntax readings ending with the current user, before the first operation. It returns a proposed destination, timing and a possible coordinate. The two compressed [destination](../../models/toolVSS/destination.npz) and [disclosure](../../models/toolVSS/disclosure.npz) estimators total 1,312,413 bytes, excluding reader and binding networks. They use the [same attribution and CC BY-SA 4.0 terms](https://github.com/ml-circuits-research/sop-llm-dataset/blob/574bd63b/dataset/toolVSS/DISCOURSE.md). [Direct CPU replay](replay.json) from syntax matched all 5,526 development, 9,078 test and 5,000 isolated decisions in this study.

After [first operation preparation](../first_operation/README.md#reproduction) run from the code repository root. The last two commands can use the published numeric ledgers alone.

```bash
source experiments/next_disclosure/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$NEXT/acquisition.py" train
python "$NEXT/acquisition.py" dev test soda
CUDA_VISIBLE_DEVICES=0 python "$NEXT/fit_disclosure.py"
python "$NEXT/score_disclosure.py"
python "$NEXT/replay_disclosure.py"
python "$NEXT/score_disclosure.py" --verify
python "$NEXT/exchange.py"
```
