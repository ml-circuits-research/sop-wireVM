# Binding independent answers in one frame

We kept the agent's chronology and reinterpreted its earned replies together for assigning read-only arguments.<br>
On the same 1,254 long test paths, mean completions requiring two actual interventions stayed at 16.8. Wrong proposals on all test paths rose from 353.4 to 360.2.<br>
Keep the previous observer. The assisted order comparison did not translate into an autonomous gain.

## Why test this?

In the [controlled comparison](../independent_requests/README.md#does-order-affect-the-interpretation), the same words could give different assignments depending on how the replies were grouped. The new [view](../../wirevm/tools/answer_frame.py) uses only its own requests and the user replies it has obtained. It has no access to the experimental block or to simulator annotations. If the agent asked at least two disjoint questions about one service, it projects the opening and a combined observation of the replies in chronological order. Only assignments of overlapping read-only nominations whose contracts cover the requested fields can change. The original chronology, request memory, nominations, candidate evidence features and transaction rules remain in place. Some of these original features may disagree with a revised assignment. Check the [protocol](protocol.md) for the exact intervention.

## Paired results

Run the five original policies from [the replication](../independent_requests/replication.md). Verify identical choices through the first two actions. Require success in both orders of any combined user replies. A wrong proposal below uses source order, with the reversed control reported separately. No external service is called.

| Dialogue count averaged over five initializations | Dev original | Dev combined | Test original | Test combined |
|---|---:|---:|---:|---:|
| Reached two prior interventions on long paths in both runs | 54 | 54 | 75.8 | 75.8 |
| Exact after at least two actual interventions | 23 | 22.6 | 16.8 | 16.8 |
| All historically long, including shorter solutions | 73.2 | 72.8 | 65 | 65 |
| All historical completions | 725 | 725 | 1,271 | 1,271.4 |
| All completions including robust alternatives | 784 | 783.6 | 1,327.2 | 1,327.2 |
| Wrong proposals, source order | 176.6 | 176.2 | 353.4 | 360.2 |
| Wrong proposals, reversed within each group | 178.8 | 178.4 | 352.4 | 357.8 |

On 769 development and 1,254 test dialogues with at least two historical interventions, the primary differences in percentage points are −0.05 [−0.16, 0.00] and 0.00 [−0.30, 0.32]. In source order, wrong proposals on 4,201 test dialogues increase by +0.16 [0.06, 0.28]. SODA exposure stays at 2,570.4 out of 5,000 since the initial view cannot change. We resample whole dialogues with all five seeds together. The results apply to previously examined panels.

This experiment can affect only decisions reached after acquiring multiple replies. Even in the simulation, only about 6% of long test paths get that far in both response orders. Grouping words also cannot recover every absent value or establish which statement corrects another. [Sealed replay](sealed.json) · [All outcomes](results.json).

## Reproduction

Use [the original setup](../independent_requests/README.md#reproduction) and [sibling data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/625ca2c5d5761a465231bb43486496d77a92c138/dataset/toolVSS). Reconstruct the full replays from the original traces and changed suffixes. Check their hashes against the independent run.

```bash
source experiments/answer_frame/env.sh
python "$AF/assess_frame.py" --verify
```

Rebuilding requires the five pairs of external weights and reader caches.

```bash
source experiments/answer_frame/env.sh
python "$AF/replay_frame.py"
python "$AF/assess_frame.py"
```
