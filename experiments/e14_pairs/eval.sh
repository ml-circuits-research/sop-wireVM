#!/bin/bash
set -euo pipefail
F=experiments/e13_dialogue
G=experiments/e14_pairs
D=${WIREVM_DATA:-../external-data/wirevm}
export WIREVM_GUARD=1
for name in "$@";do
  cutoff=$((SECONDS+900))
  until [ -s "$G/$name/browser.json" ];do
    if (( SECONDS>cutoff ));then exit 1;fi
    sleep 3
  done
  model="$D/models/e14/$name/browser.zip"
  WIREVM_PANEL=$G node "$F/panel.mjs" rvss "$model" "$G/$name/rvss.json" & first=$!
  WIREVM_GUARD=0 node "$F/panel.mjs" rvss "$model" "$G/$name/short.json" & second=$!
  node "$F/contrast.mjs" rvss "$model" "$G/$name/contrast.json" & third=$!
  wait "$first"
  wait "$second"
  wait "$third"
  WIREVM_PANEL=$G node "$F/panel.mjs" brainvss "$model" "$G/$name/brainvss.json"
  echo "$name done"
done
