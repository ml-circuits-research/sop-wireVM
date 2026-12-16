#!/bin/bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
for n in 32 64 96 128 145;do
  until [ -s "$D/e16/adjacent/check-$n.json" ];do sleep 5;done
  node "$I/compatibility.mjs" "$n" > "$I/parity-$n.json"
  model="$D/models/e16/wave-10/focused/browser.zip"
  node "$I/panel.mjs" "$model" rvss "$I" "adjacent-$n" "$I/wave-10/focused/fresh-adjacent-$n.json"
done
for wave in 10 39;do
  dest="$I/wave-$wave/focused"
  until [ -s "$dest/browser.json" ];do sleep 15;done
  model="$D/models/e16/wave-$wave/focused/browser.zip"
  if [ "$wave" = 39 ];then node "$I/panel.mjs" "$model" rvss "$I" adjacent-145 "$dest/fresh-adjacent-145.json";fi
  node "$I/panel.mjs" "$model" brainvss "$I" adjacent-145 "$dest/fresh-brainvss-adjacent-145.json"
  node "$I/panel.mjs" "$model" rvss experiments/e14_pairs adjacent-145 "$dest/long-adjacent-145.json"
  node "$I/panel.mjs" "$model" rvss experiments/e13_dialogue adjacent-145 "$dest/short-adjacent-145.json"
done
