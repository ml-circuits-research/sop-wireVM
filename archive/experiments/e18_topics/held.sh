#!/bin/bash
set -euo pipefail
K=experiments/e18_topics
python "$K/held.py" inputs
node "$K/held.mjs" read
jobs=()
for arm in old-direct old-search brief-direct brief-search;do
  node "$K/held.mjs" "$arm" &
  jobs+=($!)
done
CUDA_VISIBLE_DEVICES="" python "$K/held.py" bpe
for pid in "${jobs[@]}";do wait "$pid";done
python "$K/held.py" prepare
