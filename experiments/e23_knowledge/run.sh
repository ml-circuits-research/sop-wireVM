#!/bin/bash
set -euo pipefail
Q=experiments/e23_knowledge
export WIREVM_CACHE=${WIREVM_DATA:-../external-data/wirevm}/e23/readings
python "$Q/probes.py" create
for tag in "$@";do
  for ((s=0;s<1800;s+=3));do
    [[ -s "$Q/$tag/train.json" ]] && break
    sleep 3
  done
  [[ -s "$Q/$tag/train.json" ]]
  python "$Q/probes.py" "$tag" rvss &
  pid=$!
  python "$Q/probes.py" "$tag" spacy
  wait "$pid"
done
