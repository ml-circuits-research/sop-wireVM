# Research history

The early experiments explored free conversation, tool selection and navigation in recorded dialogue.<br>
Execution on new wording remained unreliable even when a narrower prediction score improved.<br>
On 16 December 2026 we retired these paths from the live editor and preserved them here.

## Which revision?

[44d8f89d](https://github.com/ml-circuits-research/sop-wireVM/tree/44d8f89d) is the last combined tree.
[ecdfc9ed](https://github.com/ml-circuits-research/sop-wireVM/commit/ecdfc9ed) separated the reusable components.
[1d7f4114](https://github.com/ml-circuits-research/sop-wireVM/commit/1d7f4114) moved the retired families below.
[17eac756](https://github.com/ml-circuits-research/sop-wireVM/commit/17eac756) restored a dynamically loaded VM dependency and [88d11a08](https://github.com/ml-circuits-research/sop-wireVM/commit/88d11a08) moved the old hand-written check tests.
The browser kept its older modes through [a3568ee](https://github.com/ml-circuits-research/nlu-demo/tree/a3568ee). Demo cleanup landed in [30eff1b](https://github.com/ml-circuits-research/nlu-demo/commit/30eff1b).
These are Git revisions. Some lines had already stopped training or had never shipped.

## What we learned

| Family | Outcome and decision | Preserved paths |
|---|---|---|
| M0, arithmetic, KB and first tool lessons | Toy tasks exposed checks specific to a task. Keep generic contracts and VM tests, retire the first model and its hand-written checks. | [M0](experiments/baseline_m0), [first pilots](experiments/e1_toy), [teaching](experiments/e6_teach), [tests](tests) |
| Free text wireVSS and searchVSS | Ranking alternatives could still select generic stock replies. The current wireVSS predicts tool calls, with observed effects. | [Chat](experiments/e10_chat), [ranking](experiments/e21_selection), [coherence](experiments/e35_coherence), [lexical comparison](experiments/e36_lexical), [browser](browser) |
| pointVSA | Predict one point for a wire. Preference for the original history on 970 development examples fell from 79.28% to 75.88% over eight passes with 12 layers. Context matching alone could not validate the decoded reply. | [Point](experiments/e25_point), [scale](experiments/e28_scale), [results](experiments/e29_facts/results.json) |
| circuitVSS | Predict a point for the full reply. The corresponding preference fell from 73.30% to 67.73%. Neither trial establishes why reconstruction failed. | [Circuits](experiments/e19_circuits), [shared evaluation](experiments/e29_facts), [benchmarks](experiments/e33_bench) |
| Early toolVSS conversation, proof, memory, tone and similarity | A correct plan with forced decisions could mask selection errors. Keep source references and finite dialogue actions, retire those policies. | [Planning](experiments/e37_planning), [reasoning](experiments/e48_reasoning), [audit](experiments/e52_audit), [expectations](experiments/e54_expect), [similarity](experiments/e71_brain_similarity), [support](experiments/e72_support), [doors](experiments/doors) |
| Dialogue navigation, labyrinthVSS and service bookings | A recorded continuation could supply information the assistant would never obtain by itself. Evaluate effects after the assistant's own calls. The side kit was set aside by decision of the owner. | [Navigation](experiments/navigation), [service dialogues](experiments/service_dialogues), [trajectories](experiments/trajectory), [verification](experiments/verified_actions), [side projects](side-experiments) |
| Early drawing policy and mixed demo | The extended drawing pilot solved 63/128 held dialogues vs 60/128 before. The increase was inconclusive. Retain the wording panel and replace the pilot with a shared executable dataset. | [Drawing pilot](experiments/diagram_dialogue), [old packages](models), [previous plan](https://github.com/ml-circuits-research/sop-wireVM/blob/44d8f89d/PLAN.md) |

The history preference in the table compares the real context with a shifted one, including the current message. It is not a conversation success rate. See the [original ledger](experiments.md) for definitions and commands. Older [designs](docs/specs), [data](dataset), [contracts](schemas), [source](wirevm), [utilities](tools) and [training environment](spark) retain their old relative paths. Two reused files now live under [editor](../experiments/editor) as `publish.py` and `clinc-intents.csv`.

Historical scripts assume the old root and may require external data. To reproduce them without mixing imports, use a separate worktree.

```sh
git worktree add --detach ../wirevm-history 44d8f89d
```

The move preserves Git history and stored objects. It does not reduce a full clone.
