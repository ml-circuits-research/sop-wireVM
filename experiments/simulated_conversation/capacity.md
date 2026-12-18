# Capacity of a saved session

Each of four controls runs 100 requests on one persistent world using the CPU rVSS reader and the 66-operation editor.
The final column of [capacity.csv](capacity.csv) flags requests whose complete target would exceed the current positional budget.
These are prescribed programs. The result measures space and replay, with no prediction model or dialogue quality score.

## Results

All 400 transactions committed. Every save reopened and reserialized identically.
Each row below starts with a fresh blank world. The first two controls start by
storing the home city of the same four people, one per request. The last two
use the same ordered list of 100 distinct names, one new contact or node per
request. The fixed catalogue has 175 wires. The model budget is 256 dynamic
positions and the VM working limit is 4,096 wires.

| Control | Wires saved after 100 | Current world after 100 | Active claims after 100 | Peak decision positions | Requests over 256 |
|---|---:|---:|---:|---:|---:|
| 4 people, then 96 city lookups | 22 | 18 | 4 | 45 | 0 |
| 4 people, then 96 city corrections | 118 | 114 | 4 | 47 | 0 |
| 100 people sharing the friend role | 310 | 306 | 100 | 332 | 26 |
| 100 nodes without edges | 10,608 | 205 | 0 | 229 | 0 |

Contact 75 starts at 250 positions. Linking the person takes the input to 253.
Writing the name takes it to 257 for STOP, which the current policy cannot score.
At contact 78 the first decision alone takes 259. Counts after overflow describe
the executor continuing under prescribed commands. Different wording, more facts
per person or extra calls can move both boundaries.

The 96 superseded city claims remain in the journal but disappear from the
policy input. Conversely each new contact adds an entity, a claim and a mention.
The node file grows to 1,571,207 bytes because 10,403 of its wires are checkpoints.
At the start of request 100 the policy sees 202 state wires, 18 request wires,
one marker and the first decision. The node call adds six wires and another
decision, bringing the total to 229.

## Reproduce

From the WireVM root in the rVSS environment, with the sibling soplang-nlu
checkout and the knowledge package installed, run the following command.

```sh
source ~/nlp-venv/bin/activate
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:experiments/diagram_dialogue
export CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
D=experiments/simulated_conversation
node "$D/capacity.mjs" > "$D/capacity.csv" 2> "$D/capacity.json"
sha256sum "$D/capacity.csv"
```

[capacity.json](capacity.json) records the exact runtime fingerprints, final world
hashes, summary counts and expected CSV digest. No examples are written to the
training bank. Each request uses the preceding saved SOP state after a checked
round trip. Every pointer must already exist and pass its type check. Every
transaction must commit, advance the clock and pass a control-specific state or
answer check. The control continues to run on the executor after policy overflow.

## What is counted

* `saved_before` and `saved_after` count serialized SOP wires including initial,
  undo and redo snapshots. `current_after` includes the clock, live document and
  journal, even superseded claims. The difference counts the checkpoint frames
  and their contents. Serialized bytes measure a separate storage cost.
* `public_state_before` counts the displayed board, history summary, entities,
  active facts, references and other public session wires available at request
  start. Undo snapshots and superseded claims stay out of this projection.
* `request_wires` includes the current channel turn, reader syntax, derived
  literals and evidence, and editor issue handles. `markers` adds typed tool
  observations. The first decision takes one more position. Each completed call
  adds its published wires, including the call, and one new decision position.
  `positions` lists the actual encoder lengths in order through STOP. Automatic
  checks performed by the host at commit occur after that decision.
* The shared catalogue reserves pointer IDs outside that sequence. The VM's
  working-wire limit applies to its live transaction, separately from the
  model's position table and the size of the saved file. The browser would
  refuse a decision beyond the model limit. This control checks the target
  through the real executor without asking a network to score it.
