# SimulatedConversation transfer objectives

The sampler prepares independent evaluation objectives for four conversation abilities.
Eight offline sessions reached their targets using scripted test decisions, the rVSS reader and the 66-operation executor.
Reserve actual transfer conversations for evaluation and assess the model choices separately.

## Freeze before collecting turns

From the repository root with the sibling data repository and the usual rVSS environment, choose a fresh seed and a session count in multiples of four for equal allocation. Run the following commands with `SEED`, `COUNT` and an external `OUT` set. Both commands are local and make no provider calls.

```sh
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
D=experiments/simulated_conversation
python3 -B "$D/transfer_goals.py" "$SEED" "$COUNT" --manifest > "$OUT/transfer-manifest.json"
python3 -B "$D/transfer_goals.py" "$SEED" "$COUNT" > "$OUT/private-goals.json"
```

Freeze the manifest together with the two repository revisions, actor and assistant versions, prompts, protocol, seed, count and turn limit. Use a different simulated human from the training sources. The generator supplies outcomes to the human only. It has no policy, example messages or target programs. Keep all resulting sessions, verdicts and cached exchanges outside the training bank. Keep the total attempted count even when the dataset exporter retains only completed sessions.

The CLI emits the same ordered list as `list(generate(seed, count))`. Every cycle of four shuffles the families. Increasing count keeps the existing prefix. The manifest binds each zero-based index to both the exact objective and its configuration. SHA-256 uses UTF-8 JSON with sorted keys, no spaces and literal Unicode. Configuration keeps entity order, categories, fields, correction and recall requirements, node attributes, directed endpoints and board constraints. Names and individual values are removed. A configuration can recur across independent sessions.

| Family | What the executor can establish | What the turn reviewer must check |
|---|---|---|
| `transfer-reference` | Two different people, separate cities, a name and three later reports. | An actual reference or ellipsis has an unambiguous referent in public state. |
| `transfer-correction` | Two household objects and distinct initial colours. At least one correction in a later committed turn. Both final colours reported. | Whether the update was requested and left the other object intact. |
| `transfer-return` | A renamed node with the same identity, a directed edge and earlier personal facts recalled. | The conversation actually switched topics and resumed the earlier one. |
| `transfer-composite` | Three named nodes, two colours, two directed edges and sometimes a relative position. | A single user message actually requested multiple effects, and all occurred. |

Tag actual turns from the public state and request. A family describes an opportunity. A final successful session cannot certify the quality of an intermediate step, whether the user followed a style suggestion or whether an earlier repair was justified.

## Independence checks

The eligibility pool uses single-word ASCII names and labels compatible with the current literal handles. It includes 91 given names from `k.people`, 403 cities from `k.geo`, 17 relative or occupation words from `k.words`, 11 household nouns from `k.objects` and 34 bird names from `k.animals` as diagram labels. The manifest records the source wire for every selected term. The pool excludes previous simulator names, roles, locations, capital questions and answers, editor client values and board labels from the verified training shards, case-insensitively across all categories. Colours are shared properties. Alias meanings, spontaneous language and previous exposure in the original editor corpus remain possible.

```sh
python3 -B "$D/transfer_test.py" -v
CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 node --test "$D/transfer.test.mjs"
```

The Python checks compare every eligible identity against the saved objective item, value and correction in five preceding Terra modules. They also compare 160 offline outcomes with 120 from each of the three earlier generators. No identity or sampled configuration overlapped. This is a finite check.

The JavaScript checks use fixture seed `offline-transfer-0`. Its 80 sampled objectives have 80 distinct exact hashes, 14 structural configurations and no reuse of the 858 excluded values. The exact list digest is `ad9e43efb361ed53c3ab0e12ef508c0265cb187064201ad946b3d16c7e3af5c8`. The first eight scenarios exercise the real CPU reader, policy pointer masks, executor, Save/Open after each request and private outcome checker. The fixed test messages and decisions exist only in the test file. Keep these fixture seeds out of the evaluation.

## Fixed review cohort

The run `new-dialogue-transfer` has 176 independent objective draws, 44 per family. Generate with `--design transfer --seed new-dialogue-transfer --sessions 176`. Sol plays the user, Terra chooses actions. Do not pool these requests with generation for training. Mark actual turns by independently reading the request and preceding context. The requested style alone cannot certify which phenomenon occurred.

Run `experiments/augmentation/freeze.py --evaluation` on the committed module and its independent reviews. The output has purpose `evaluation`, split `transfer`, a separate report format and no training encoder. The augmentation trainer rejects it. Compare using [the transfer evaluator](../augmentation/transfer/README.md). For training use `--design observed --seed actor-conversation --sessions 60` and `--design board --seed actor-board --sessions 30`, with Terra in both isolated actor contexts.
