#!/bin/bash
set -euo pipefail
F=experiments/e13_dialogue
G=experiments/e14_pairs
D=${WIREVM_DATA:-../external-data/wirevm}
for name in polarity-25 polarity-100;do
  cutoff=$((SECONDS+900))
  until [ -s "$G/$name/browser.json" ];do
    if (( SECONDS>cutoff ));then exit 1;fi
    sleep 2
  done
  model="$D/models/e14/$name/browser.zip"
  WIREVM_GUARD=1 WIREVM_PANEL=$G node "$F/panel.mjs" rvss "$model" "$G/$name/rvss.json" & first=$!
  WIREVM_GUARD=0 node "$F/panel.mjs" rvss "$model" "$G/$name/short.json" & second=$!
  node "$G/nuance.mjs" rvss "$model" "$G/$name/nuance.json" & third=$!
  wait "$first"
  wait "$second"
  wait "$third"
done
