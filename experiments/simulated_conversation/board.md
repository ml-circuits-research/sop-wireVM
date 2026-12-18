# Private drawing objectives for SimulatedConversation

The generator varies fifteen short drawing tasks over the training split.
Each objective passed an offline fixture in the real typed executor with rVSS, including serialization between turns.
This verifies feasibility. Actual user wording and assistant decisions remain to be evaluated.

## Integration

Call `board_goals.generate(seed, count)` and pass the usual final nodes, directed edges and the private `changes` object only to the human role. Earlier and final configurations belong on distinct turns. The assistant receives its normal public inputs. No target program, target phrasing or expected response is sampled.

For goals with `changes`, call `boardCheck(goal, session, records)` in place of the two generic board predicates. Keep the existing checks for outstanding clarifications and extraneous facts. Supply the restored SOP session and the committed observation records produced by replay. Preserve `changes` in the private objectives table.

Each seeded cycle covers arrow reversal, changing either endpoint, caption, line styling, grouping, ungrouping, chart correction, clearing a chart while keeping a node, undo, redo, duplication, relative positioning, position exchange and explicit dimensions. The order varies. The checker matches exact object and chart membership, relevant attributes and directed endpoints. It checks stable object IDs for changes across turns. For undo, redo and duplication it also verifies the action and its linked revision, observation and result. A matching final appearance alone cannot establish those operations.

## Data and checks

Only three `editor-circuits-v1` training shards supply values. Connections and resizing use their first shards. Chart values come from shard 00180 of generated. The generator verifies the edition, manifest and uncompressed shard hashes. These shards provide 89 labels, 5 non-default colours, 2 line styles, 246 amounts and 7 dimension pairs. Writing styles come from the existing `styles.txt`.

From the WireVM root, with sop-llm-dataset and soplang-nlu alongside it, run the offline checks.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice -n 15 node --test experiments/simulated_conversation/board-goals.test.mjs
```

All 16 tests passed. The fixtures exercise all fifteen outcomes plus seeded cycle coverage. They reject incomplete histories, replacement arrows with the right endpoints, missing receipts, wrong goals and extra objects. Test actions never enter the generator. These checks require no provider or GPU.
