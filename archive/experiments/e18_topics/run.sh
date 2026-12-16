#!/bin/bash
set -euo pipefail
K=experiments/e18_topics
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
wave=$1
evaluate(){
  local variant=$1
  local model="$D/models/e18/wave-$wave/$variant/browser.zip"
  local out="$K/wave-$wave"
  local jobs=()
  for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:$I;do
    for mode in greedy selector;do
      node "$I/panel.mjs" "$model" rvss "${entry#*:}" "$mode" "$out/${entry%%:*}-$variant-$mode.json" &
      jobs+=($!)
    done
  done
  for pid in "${jobs[@]}";do wait "$pid";done
}
python "$K/fit.py" "$wave" brief
evaluate brief &
panel=$!
python "$K/fit.py" "$wave" control
wait "$panel"
evaluate control
python "$K/questions.py" "$wave"
