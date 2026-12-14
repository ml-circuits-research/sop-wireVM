#!/bin/bash
set -euo pipefail
J=experiments/e17_review
D=${WIREVM_DATA:-../external-data/wirevm}
wave=$1
model="$D/models/e16/wave-$wave/focused/browser.zip"
test -s "$J/context/rvss-inputs.json"
node experiments/e16_transfer/panel.mjs "$model" rvss "$J/context" greedy "$J/wave-$wave/context-greedy.json" &
pid=$!
node experiments/e16_transfer/panel.mjs "$model" rvss "$J/context" selector "$J/wave-$wave/context-selector.json"
wait "$pid"
