#!/bin/bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
until [ -s "$I/relevance.json" ];do sleep 5;done
node "$I/parity.mjs" > "$I/parity.json"
node "$I/panel.mjs" "$D/models/e14/polarity-100/browser.zip" rvss "$I" shadow "$I/polarity/shadow.json"
for wave in 10 39;do
  for stage in mixed focused;do
    dir="$I/wave-$wave/$stage"
    until [ -s "$dir/browser.json" ];do sleep 15;done
    model="$D/models/e16/wave-$wave/$stage/browser.zip"
    for entry in fresh:$I long:experiments/e14_pairs short:experiments/e13_dialogue;do
      panel=${entry#*:}
      key=${entry%%:*}
      node "$I/panel.mjs" "$model" rvss "$panel" rerank "$dir/$key-rerank.json"
    done
  done
done
