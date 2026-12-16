#!/bin/bash
set -euo pipefail
F=experiments/e13_dialogue
D=${WIREVM_DATA:-../external-data/wirevm}
for name in "$@"; do
   limit=$((SECONDS+1200))
   until [[ -s "$F/$name/browser.json" ]];do
      if (( SECONDS>limit )); then exit 1; fi
      sleep 4
   done
   for reader in rvss brainvss;do
      node "$F/panel.mjs" "$reader" "$D/models/e13/$name/browser.zip" "$F/$name/$reader.json"
      echo "$name $reader"
   done
done
