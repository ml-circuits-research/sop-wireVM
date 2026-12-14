#!/bin/bash
set -euo pipefail
N=${EXPERIMENT:-experiments/e20_generalize}
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
for tag in "$@";do
  model="$D/models/${MODEL_GROUP:-e20}/$tag/browser.zip"
  dir="$N/$tag"
  for ((s=0;s<1800;s+=5));do
    [[ -s "$dir/train.json" ]] && break
    sleep 5
  done
  [[ -s "$dir/train.json" ]]
  pids=()
  for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:$I;do
    node "$I/panel.mjs" "$model" rvss "${entry#*:}" greedy "$dir/${entry%%:*}-greedy.json" &
    pids+=($!)
  done
  for pid in "${pids[@]}";do wait "$pid";done
done
