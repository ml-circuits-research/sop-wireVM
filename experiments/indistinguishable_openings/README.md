# Can the opening determine a unique step?

We grouped exact opening messages and asked how often a single action could reproduce their recorded continuations.<br>
On 1,254 long test paths, 181 first actions were unavailable and identical messages force at least 57 more mismatches. The five agents matched 122.2 first actions on average.<br>
Keep both evaluation rules. Identical openings explain only part of the failure. Learning from a set of supported actions is worth testing.

[Protocol and prior inspection](protocol.md) · [Results](results.json) · [Code](openings.py) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/66cd48f3be6d832e374407fde1e6a31476a8db91/dataset/toolVSS)

## The limit of one action for one observation

Within one split, the same literal string identifies the same reading, initial history, date origin and public catalog. Under these inputs a deterministic policy must choose the same action. For each set of identical messages, count how many records accept each possible opening move. Even a perfect lookup table keyed by message could satisfy only the largest of those counts. The bound for a randomized action in expectation is no higher when randomization is independent of the hidden record.

We distinguish the [historical path](../matched_interventions/protocol.md) from [conditional alternatives](../independent_requests/protocol.md). Conditional alternatives allow a request for a different whole group of independent fields or their union up to the public field limit. A reply may still depend on the original wording and order. This sensitivity check cannot tell us how a person would answer. Both evaluations use identical decisions. The agents never see the groups, later destinations or checker annotations.

| First step | Dev long | Test long | Dev all | Test all |
|---|---:|---:|---:|---:|
| Dialogues | 769 | 1,254 | 2,482 | 4,201 |
| Distinct literal openings | 715 | 1,160 | 2,273 | 3,813 |
| Historical action unavailable in menu | 33 | 181 | 320 | 757 |
| Further inevitable mismatches | 40 | 57 | 87 | 112 |
| Historical upper bound | 696 | 1,016 | 2,075 | 3,332 |
| Agent matches, historical | 73.4 | 122.2 | 1,030.4 | 1,783.6 |
| No accepted action in menu with alternatives | 32 | 177 | 319 | 753 |
| Further inevitable mismatches with alternatives | 24 | 33 | 57 | 71 |
| Upper bound with alternatives | 713 | 1,044 | 2,106 | 3,377 |
| Agent matches with alternatives | 318.4 | 392.2 | 1,275.4 | 2,053.6 |

Long paths have at least two interventions before the first operation. The upper bound is computed independently for each panel. For the long subset the evaluator knows which records belong to that subset. The policy does not. Agent matches are means over five frozen policies. The check reproduced the original menu sizes, choices and first-step acceptance on every opening. The difference of 270 on long test paths is entirely a change of evaluator. The remaining 651.8 matches below the flexible upper bound include possible irreducible uncertainty among unique surface messages. They are not a forecast of attainable improvement.

## Why do identical openings branch?

In a preliminary test grouping, 295 of 4,201 dialogues shared a message with conflicting projected first steps. Unsupported actions include example-bearing questions or actions with no representation. After excluding unsupported records and regrouping, 234 dialogues in 78 conflicting groups remained. The following breakdown uses representable recorded actions before any restriction to nominated methods and menu assignments. A group receives the first applicable explanation from the table.

| Conflict within identical supported openings | Groups | Dialogues | Inevitable misses, historical | With alternatives |
|---|---:|---:|---:|---:|
| Different first service or method | 14 | 55 | 25 | 25 |
| Same destination, different sets of requested fields | 17 | 56 | 31 | 23 |
| Same field set, different question bundles | 42 | 112 | 54 | 25 |
| Same bundles, different first request | 5 | 11 | 5 | 1 |
| Total | 78 | 234 | 115 | 74 |

A destination is the exact service and method of the first operation. Bundles are the multiset of field sets requested before that operation. Sharing bundles does not require identical later values or user replies. Different destinations within a group do not imply every pair differs in destination. The lower bound over supported records is 1,002 historical disagreements in training and 693 with conditional alternatives. Across the full test panel the corresponding numbers are 115 and 74. When menu restrictions remove actions, some disagreements move to the unavailable category.

## Verification

The sibling ledgers retain split-local equality identifiers, menus as acceptance masks and actor choices. Use the [parent setup](../independent_requests/README.md) for full regeneration. Omit the flag to recreate the records and verify the live opening decisions against the frozen trajectories.

```bash
source experiments/answer_interpretation/env.sh
python experiments/indistinguishable_openings/openings.py --verify
```
