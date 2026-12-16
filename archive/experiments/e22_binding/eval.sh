#!/bin/bash
set -euo pipefail
P=experiments/e22_binding
D=${WIREVM_DATA:-../external-data/wirevm}
tags=(ordinary1 ordinary3 binding1 binding3)
if [[ ${1:-} == recall ]];then
  pids=()
  for tag in "${tags[@]}";do
    for ((s=0;s<900;s+=3));do
      [[ -s "$P/$tag/train.json" ]] && break
      sleep 3
    done
    node experiments/e14_pairs/recall.mjs "$D/models/e22/$tag/browser.zip" "$P/$tag/recall.json" &
    pids+=($!)
  done
  for pid in "${pids[@]}";do wait "$pid";done
else
  EXPERIMENT="$P" MODEL_GROUP=e22 bash experiments/e20_generalize/eval.sh "${tags[@]}"
  CUDA_VISIBLE_DEVICES='' python "$P/metrics.py"
fi
