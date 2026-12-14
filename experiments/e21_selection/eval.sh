#!/bin/bash
set -euo pipefail
O=experiments/e21_selection
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
node experiments/e17_review/selector.mjs "$D/e21" > "$O/parity.json"
pids=()
for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:$I;do
  node "$I/panel.mjs" "$D/models/e18/wave-22/brief/browser.zip" rvss "${entry#*:}" selector "$O/${entry%%:*}-selector.json" "$D/e21/selector.bin.gz" &
  pids+=($!)
done
for pid in "${pids[@]}";do wait "$pid";done
