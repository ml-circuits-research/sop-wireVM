# Does the current message belong to the task?

We trained toolVSS to compare an utterance with prior exchanges while separating the inferred goal from service availability.<br>
On test, the native history won 93.38% of cross-service comparisons. Isolated SODA question proposals fell from 461 to 3 while observed disclosure hits fell from 430 to 399.<br>
Use continuity as a research signal for retaining multiple dialogue threads. Within the same operation, preference fell to 54.11% when the final exchange stayed together.

[Pre-fit protocol](protocol.md) · [Background preparation](background.json) · [Training](fit.json) · [Results](results.json) · [Closer controls](closer.json) · [Ledger and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/c83bbdd9/dataset/toolVSS/DISCOURSE.md#does-this-utterance-belong-to-the-observed-task)

## Separate the goal and the available operations

The [previous learned filter](../question_value/README.md) transferred poorly. Here the full public catalog supplies the coordinate system even when an operation is disabled. The estimated goal stays the same. A nomination is withheld if its own service is disabled. This is a programmed property. On all 430 previously correct test choices it prevents switching to an alternative service, including the 90 that did so under renormalization. It cannot repair an initially incorrect goal. Across **all** 9,078 positions, the simple product still proposes 79 questions when the required service is disabled, down from 756 under renormalization. Adding history membership leaves 72. These residual questions concern other services. No result concerns a service missing entirely from the public index.

## Learning from the order of speaking

Each training pass contains 39,339 original prefixes, 39,339 with a background replacement and 13,506 with the last utterance exchanged between tasks at the same step. We prepared 42,000 background messages by hashing 350 conversations per SODA module 0–119 and rereading one turn per conversation using the same spaCy-direct reader as for training tasks. A fixed subset was used. No intent labels, human judgments, pretrained language vectors or free generation. The first simulated service call defines the endpoint of the measured window. The log identifies different services for constructing the pairs. Neither network sees those identities. The current-only control ignores all preceding exchanges. The history model reads the paired VSA points of finished exchanges with a 64-coordinate GRU, then combines the state, the current point's projection and their elementwise product. Both have 187,137 parameters.

The evaluation uses rVSS and the previously examined held-out populations. A native exchange may be ambiguous. A transplant can still be coherent. Source membership is known, conversational suitability remains uncertain. Distinguishing SODA style from service language could be easy. The primary test therefore uses only service dialogues. For each disjoint pair we compare the score of the **same last message** in its original and foreign histories, then do the reverse. We give ties within 0.00001 logit units half credit to avoid crediting arithmetic noise. The control tied throughout. The two histories share the same turn index.

| Population | Pairs | Native history preferred | Both directions strictly correct |
|---|---:|---:|---:|
| Development, different services | 942 | 95.12% | 852 |
| Test, different services | 1,503 | 93.38% | 1,310 |
| Development, same operation | 934 | 72.75% | 486 |
| Test, same operation | 1,484 | 68.77% | 666 |

The test gain over ties was 43.38 percentage points [42.48, 44.24] with 10,000 paired bootstrap resamples. The last two rows are [post-score checks](closer.py) using the same selection of eligible steps. Keeping the final system message and user reply together and exchanging the older history reduced preference to 78.14% across services and 54.11% within the same operation. The latter difference from exchanging the last user message alone is −14.66 points [−16.61, −12.70]. These results support topic and immediate exchange recognition. They give much weaker evidence for detailed continuity across longer horizons.

## Effect on question proposals

The control and history checks can withhold an earlier [product-score](../question_value/README.md) proposal when estimated membership is below 0.5. The primary ranking above does not use a cutoff. Numbers below count candidates only. The system sends nothing. An observed hit means that the next user message on the recorded path first supplies a particular argument literally. We cannot infer the response to a new question from this measure.

| Test population | Product | Check current only | Check history |
|---|---:|---:|---:|
| Full-catalog questions / 9,078 | 940 | 919 | 878 |
| Observed hits / 1,894 eligible decisions | 430 | 417 | 399 |
| Repeated coordinates / 4,877 earlier decisions | 59 | 57 | 53 |
| Wrong methods / 4,877 earlier decisions | 115 | 112 | 107 |
| Questions at the actual call / 4,201 | 28 | 28 | 26 |
| Isolated held-out SODA / 5,000 | 461 | 5 | 3 |
| Final user message presented alone / 4,201 | 72 | 2 | 5 |
| Question with the original continuation / 3,006 | 192 | 187 | 172 |
| Question with a different service continuation / 3,006 | 144 | 140 | 23 |
| Question after a SODA replacement / 3,006 | 275 | 5 | 0 |
| Original hit and silence on the SODA replacement / 3,006 | 48 | 83 | 78 |

The history model loses 31 product hits, −1.64 points [−2.24, −1.09]. On development the loss is 12 of 453 product hits. For switched service messages, history lowers exposure by 3.89 points [−4.60, −3.19] against the current-only control. The current-only check retained more hits and performed similarly on isolated background messages. A new topic can represent a legitimate goal switch. A useful system needs a way to resume or start tasks, beyond suppressing a question. This study replaces the final message and has no subsequent return turn.

## Reproduction

After [question value](../question_value/README.md), use the original archives and the sibling SODA dataset. The [CPU entry point](../../wirevm/tools/active_goal.py) accepts public contracts and observed readings. The [continuity weights](../../models/toolVSS/continuity.npz), [destination](../../models/toolVSS/destination.npz) and [disclosure](../../models/toolVSS/disclosure.npz) total 2,010,409 bytes with [source attribution and terms](https://github.com/ml-circuits-research/sop-llm-dataset/blob/c83bbdd9/dataset/toolVSS/DISCOURSE.md). [CPU replay](replay.json) of native decisions matched all three panels, excluding the reader and operation argument binding. The last verification command uses only the published ledgers and metadata.

```bash
source experiments/active_goal/env.sh
SOP_NLU_SYNTAX_MODEL=en_core_web_lg WIREVM_CACHE="$LIVEDATA/cache" python "$LIVE/background.py"
CUDA_VISIBLE_DEVICES=0 python "$LIVE/learn.py"
python "$LIVE/check_paths.py"
python "$LIVE/measure.py"
python "$LIVE/closer.py"
python "$LIVE/replay.py"
python "$LIVE/measure.py" --verify
```
