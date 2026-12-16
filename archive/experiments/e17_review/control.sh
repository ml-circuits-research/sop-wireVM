#!/bin/bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
J=experiments/e17_review
wave=${1:-10}
model="$D/models/e16/wave-$wave/focused/browser.zip"
out="$J/wave-$wave"
mkdir -p "$out"
for entry in short:experiments/e13_dialogue long:experiments/e14_pairs fresh:$I;do
  key=${entry%%:*}
  node "$I/panel.mjs" "$model" rvss "${entry#*:}" learned "$out/$key-learned.json" &
  a=$!
  node "$I/panel.mjs" "$model" spacy-direct "$J/$key" greedy "$out/$key-spacy-greedy.json" &
  b=$!
  node "$I/panel.mjs" "$model" spacy-direct "$J/$key" rerank "$out/$key-spacy-rerank.json" &
  c=$!
  wait "$a";wait "$b";wait "$c"
done
