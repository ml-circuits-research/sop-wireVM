#!/bin/bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
J=experiments/e17_review
I=experiments/e16_transfer
until [ -s "$J/selector.json" ];do sleep 5;done
node "$J/selector.mjs" > "$J/selector-parity.json"
for wave in 10 39;do
  out="$J/wave-$wave"
  model="$D/models/e16/wave-$wave/focused/browser.zip"
  until [ -s "$I/wave-$wave/focused/browser.json" ];do sleep 10;done
  mkdir -p "$out"
  if [ "$wave" = 39 ];then bash "$J/control.sh" 39;fi
  for reader in rvss spacy-direct;do
    jobs=()
    for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:$I;do
      panel=${entry%%:*};src=${entry#*:};key=selector
      if [ "$reader" = spacy-direct ];then src="$J/$panel";key=spacy-selector;fi
      node "$I/panel.mjs" "$model" "$reader" "$src" selector "$out/$panel-$key.json" &
      jobs+=($!)
    done
    for pid in "${jobs[@]}";do wait "$pid";done
  done
done
