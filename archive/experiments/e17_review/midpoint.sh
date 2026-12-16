#!/bin/bash
# Evaluate a copy of pretraining checkpoint 22 while later modules are being prepared.
set -euo pipefail
I=experiments/e16_transfer
J=experiments/e17_review
D=${WIREVM_DATA:-../external-data/wirevm}
model="$D/models/e16/wave-22/focused/browser.zip"
out="$J/wave-22"
mkdir -p "$out"
if [ ! -s "$I/wave-22/focused/browser.json" ];then python "$I/adapt.py" 22;fi
python "$J/matched.py" 22
for reader in rvss spacy-direct; do
  jobs=()
  for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:$I;do
    panel=${entry%%:*}
    src=${entry#*:}
    if [ "$reader" = spacy-direct ];then src="$J/$panel";modes='greedy selector';else modes='greedy search selector';fi
    for mode in $modes; do
      if [ "$mode" = selector ] || [ "$reader" = spacy-direct ];then
        if [ "$reader" = spacy-direct ];then suffix=spacy-$mode; else suffix=$mode; fi
        dest=$out/$panel-$suffix.json
      else dest=$I/wave-22/focused/$panel-$mode.json;fi
      node "$I/panel.mjs" "$model" "$reader" "$src" "$mode" "$dest" &
      jobs+=($!)
    done
  done
  for pid in "${jobs[@]}";do wait "$pid";done
done
