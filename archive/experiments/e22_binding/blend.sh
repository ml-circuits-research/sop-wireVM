#!/bin/bash
set -euo pipefail
P=experiments/e22_binding
D=${WIREVM_DATA:-../external-data/wirevm}
CUDA_VISIBLE_DEVICES='' python "$P/interpolate.py"
EXPERIMENT=$P MODEL_GROUP=e22 bash experiments/e20_generalize/eval.sh half threequarters &
pid=$!
for tag in half threequarters;do
  node experiments/e14_pairs/recall.mjs "$D/models/e22/$tag/browser.zip" "$P/$tag/recall.json" &
  other=$!
  node experiments/e16_transfer/panel.mjs "$D/models/e22/$tag/browser.zip" spacy "$D/e22" greedy "$D/e22/$tag.json"
  wait "$other"
done
wait "$pid"
