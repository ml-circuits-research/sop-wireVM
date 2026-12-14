#!/bin/bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
for wave in 10 39; do
  dir=$I/wave-$wave
  until [ -s "$dir/package.json" ] && [ -s "$I/batches.json" ]; do sleep 10; done
  if [ ! -s "$dir/focused/browser.json" ];then python "$I/adapt.py" "$wave";fi
  for stage in mixed focused; do
    model="$D/models/e16/wave-$wave/$stage/browser.zip"
    out="$dir/$stage"
    bash "$I/evaluate.sh" "$model" "$out"
    node "$I/panel.mjs" "$model" brainvss "$I" greedy "$out/fresh-brainvss-greedy.json"
    node "$I/panel.mjs" "$model" brainvss "$I" search "$out/fresh-brainvss-search.json"
    node experiments/e14_pairs/recall.mjs "$model" "$out/recall.json"
  done
done
