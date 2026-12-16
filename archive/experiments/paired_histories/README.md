# Can the same last exchange lead to two different calls?

We changed one earlier identity consistently and kept the last two messages and last machine observation fixed.<br>
On 400 dependent test pairs, the full model got both calls exactly right 136 times. Removing earlier machine values left 34, despite keeping all spoken text and method identities.<br>
Preserve structured observations. Test whether teaching the same model from incomplete records can improve its use of speech.

[Protocol fixed in advance](protocol.md) · [Panel](panel.json) · [Frozen decisions](frozen.json) · [Paired outcomes](results.json) · [Numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/76ec0a9b/dataset/toolVSS/DISCOURSE.md#paired-histories)

## What counts as success

Each pair must have the correct action in **both** histories. A local action must match the service, method and entire argument map. On turns without a call, a stay decision is correct. Failing to bind an argument after selecting a method does not count as a correct stay. The [interpreter](../../wirevm/tools/projected_turn.py) consumes only current and earlier observations and returns proposals with source addresses. The two [research weight archives](../revisable_state/README.md) are unchanged. All 9,774 original prefixes reproduced the archived movements and any selected argument maps. The structured history in this study is supplied by the dataset. No service was run.

Natural pairs have the same final message, previous service and method, and next method, with different target values. Their preceding system text differs in every pair. Controlled pairs rename an earlier capitalized alphabetic value present in a noncategorical machine field and in speech. The replacement is a deterministic pseudonym with the same token lengths and case. The intervention changes earlier utterances and structured evidence together. The final system observation, its text and the last user message remain byte-for-byte identical. The reader reanalyses the changed text. Of 88,451 distinct surfaces in both populations, 91 have no valid reading. No case was removed for a bad reading.

The benchmark assumes a symbolic renaming also renames the argument of the next call when that argument is the same value. A record can have real-world dependencies that this assumption misses. This is an identity transport test. An explicit change of mind, new constraints and an autonomous conversation require further tests.

## Outcomes

Last keeps the final exchange and earlier method identity only. Speech keeps all messages and the operation identities, removing earlier arguments and results. Full restores them. The model was trained with full observations. The smaller views measure its dependence on evidence under that change in inputs.

| Set and condition | Pairs | Last | Speech | Full |
|---|---:|---:|---:|---:|
| Development, natural | 192 | 49 | 77 | 134 |
| Development, argument must change | 270 | 0 | 42 | 134 |
| Development, same action required | 1,223 | 435 | 546 | 843 |
| Development, stay | 2,065 | 2,048 | 2,037 | 2,037 |
| Test, natural | 241 | 61 | 76 | 113 |
| Test, argument must change | 400 | 0 | 34 | 136 |
| Test, same action required | 1,782 | 497 | 603 | 845 |
| Test, stay | 3,601 | 3,552 | 3,541 | 3,541 |

Restoring machine values improved exact dependent pairs by 34.07 points [28.52, 39.63] in development and 25.50 [21.25, 30.00] on test. On natural test pairs the gain was 15.35 [10.79, 19.92]. Keeping speech beyond the latest exchange also helped on natural pairs by 6.22 [2.49, 10.37]. Intervals are paired 95% estimates over 10,000 resamples of disjoint dialogue units within each category. Populations have been examined before. The categories can share dialogues, so we do not pool them. Last receives identical inputs across controlled twins. Its zero on dependent pairs follows directly.

### What breaks when only the identity changes?

| Both histories in the 400 dependent test pairs | Speech | Full |
|---|---:|---:|
| Correct movement | 290 | 290 |
| Changed name available under the required role | 246 | 289 |
| Changed name selected under the required role | 54 | 249 |
| Entire exact action among the candidates | 152 | 200 |
| Entire exact action selected | 34 | 136 |

Name selection can be correct while another field is wrong or the operation remains incomplete. The structured model got the original whole action right on 141 pairs and lost five after renaming. With speech it got 72 originals right and lost 38. Where the identity came from an earlier call argument, both whole actions were correct on 91 of 280 with full evidence and five with speech. For names only in earlier results the counts were 45 and 29 of 120.

On independent test pairs with full observations, 845 of 853 originally correct decisions survived the edit. Only 845 of *all* 1,782 pairs were fully correct. Of 3,601 no-call controls, eight saw an actual spurious complete proposal in at least one world. The other mistakes on this group included wrong directions or incomplete proposals.

## Commands

Use the [previous run](../revisable_state/README.md) and its external snapshots for original prediction parity. The last command reconstructs the scores directly from the numeric ledgers.

```bash
source experiments/paired_histories/env.sh
python "$PAIRED/build.py"
python "$PAIRED/run.py"
python "$PAIRED/measure.py"
python "$PAIRED/measure.py" --verify
```
