#!/bin/bash
# Generate directly without practice examples or an alignment-trained scoring function.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
for wave in 10 13 17 21 25 29 33 37 39;do
  dir="$I/wave-$wave"
  until [ -s "$dir/package.json" ];do sleep 15;done
  model="$D/models/e16/wave-$wave"
  CUDA_VISIBLE_DEVICES='' python browser/export.py "$model/chat.zip" "$model/browser.zip" > "$dir/browser.tmp"
  mv "$dir/browser.tmp" "$dir/browser.json"
  node "$I/panel.mjs" "$model/browser.zip" rvss "$I" greedy "$dir/fresh-greedy.json"
done
