# Learning from more than one supported next action

We trained the same toolVSS actor to give probability to any eligible next request that could obtain whole, independent observations.<br>
Long test paths completed in both simulated response orders rose from 103.2 to 117.8 of 1,254. Single-intervention completions account for 11.8 of the 14.6 gain.<br>
Retain this as evidence for grouping information. Deeper navigation is unproven. Do not deploy because overall historical success fell and social exposure increased.

[Protocol](protocol.md) · [Training sets](training.json) · [Fits](fit.json) · [Run digests](sealed.json) · [Paired results](results.json) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/bf114d0da773bf25e3509551480e83e7063056be/dataset/toolVSS)

## A local teaching signal

For a position with several supported next actions S, the loss is the negative log of the total probability the actor assigns to S. Moving probability between two supported actions at fixed total probability leaves this loss unchanged. Singletons keep ordinary cross entropy. A useful question may still have a poor continuation. Giving credit for the next observation cannot establish the value of an entire path.

We reused all 16,142 dialogues and the same 34,103 historical positions, without adding states, repeating routes or selecting only successful examples. At 3,882 positions from 3,234 dialogues we found 9,535 additional choices. Of those positions, 3,234 are openings and 648 come later. The check regenerated every affected public menu, matched the original feature matrix and confirmed reply eligibility with two implementations. No training label changed outside the [independent blocks](../independent_requests/protocol.md). When the historical action was unavailable the original stop target remained.

The agent observes only user readings, its own actions and public contracts. The host uses the private disjointness test to decide whether moving or grouping recorded requests can release the corresponding whole messages. The action remains an unordered field set for one service. No splitting of replies, future field identifiers or alternative masks are available to the model at inference. No live service is called. No language model or manual labels provide the new targets.

The action model has 25,218 parameters. We kept the earlier initialization procedure, normalization and batch order per seed. Each of the five fits used 1,608 updates over 12 passes on the GB10. Repeating control training at the first seed reproduced every original weight. The unchanged [reply interpreter](../answer_interpretation/README.md) is active for both policies. Every control trajectory, including both answer orders and social openings, matched its prior digest. Raw training losses across these objectives are not comparable.

## Which paths improve?

A long path has at least two historical exchanges before the first operation. In the independent simulation, a combined question can reduce the actual number of exchanges. Count success only when the exact operation including all supplied arguments is reached under both orders of the messages in a merged reply. The number of interventions is measured in the shorter of those two successful runs. A distinct historical score stops giving credit at the first deviation. A better simulated score can coexist with weaker reproduction of the recording.

| Mean count over five paired initializations | Dev control | Dev set | Test control | Test set |
|---|---:|---:|---:|---:|
| Long dialogues | 769 | 769 | 1,254 | 1,254 |
| First supported action on long paths | 318.4 | 323.8 | 392.2 | 417.2 |
| Exact first action in recorded order | 73.4 | 62 | 122.2 | 121.6 |
| Successful long paths in both orders | 122.4 | 131.6 | 103.2 | 117.8 |
| With one intervention | 88.6 | 100 | 78 | 89.8 |
| With at least two interventions | 33.8 | 31.6 | 25.2 | 28 |
| Long paths in recorded order | 17.8 | 14.6 | 11.4 | 14.4 |
| All dialogues successful in both orders | 901 | 926.4 | 1,421.6 | 1,418.4 |
| Unseen services successful in both orders | 329 | 330.6 | 578.8 | 577 |
| Service contact on 5,000 SODA openings | 2,570.4 | 2,788.6 | 2,570.4 | 2,788.6 |
| Immediate proposal on those openings | 530 | 456.6 | 530 | 456.6 |

Primary gains are +1.20 percentage points on development [0.55, 1.87] and +1.16 on test [0.77, 1.58]. All five test pairs improved on the primary measure. With at least two actual interventions the change is −0.29 points on development [−0.86, 0.31] and +0.22 on test [−0.03, 0.49]. The primary comparison passes and the deeper navigation comparison fails. Intervals are paired 95% empirical bootstrap intervals over 10,000 dialogue resamples with all actor seeds together. Previously inspected panels make the result exploratory. SODA is an exposure check without per-message ground truth.

## All 4,201 test openings

| End state | Historical control | Historical set | Conditional control | Conditional set | Reversed control | Reversed set |
|---|---:|---:|---:|---:|---:|---:|
| Exact | 1,329.8 | 1,315 | 1,426.4 | 1,422.4 | 1,427.6 | 1,424.4 |
| Wrong proposal | 355.6 | 353 | 382.4 | 381.4 | 379.2 | 378.8 |
| Unknown continuation | 1,540 | 1,656 | 1,299 | 1,389.8 | 1,298.2 | 1,389.6 |
| Stop | 975.6 | 877 | 1,093.2 | 1,007.4 | 1,096 | 1,008.2 |

The changed actor stops less, but more of its questions leave the observable path. Overall exact historical completion falls by 0.35 percentage points on test [−0.58, −0.12], while development rises from 796.4 to 809.4 of 2,482. Immediate operations on social openings decline but other service contacts rise. These outcomes preclude adoption. No evidence here concerns the quality of a rendered reply or the rest of a conversation.

## Reproduction

Use the [original setup](../answer_interpretation/README.md#reproduction) and the adjacent dataset repository. The checks verify the loss and gradients, the changed target sets, and the reconstructed full trajectories against the digests.

```bash
source experiments/supported_questions/env.sh
python "$EQ/check_loss.py"
python "$EQ/targets.py" --verify
python "$EQ/score_sets.py" --verify
```

For regeneration use the original training features, interpreter and actors in the same numerical environment. Only training uses spaCy-direct. All held observations use rVSS.

```bash
source experiments/supported_questions/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$EQ/targets.py"
env -u CUDA_VISIBLE_DEVICES python "$EQ/learn_sets.py"
python "$EQ/navigate.py"
python "$EQ/score_sets.py"
```
