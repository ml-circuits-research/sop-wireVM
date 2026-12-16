#!/usr/bin/env bash
# Start alongside spark/pretrain.sh in a clean run directory. A report appears after both exports.
set -euo pipefail
E=experiments/e11_scale
for ((i=1;i<=12;i++)); do
  limit=$((SECONDS+1800))
  until [[ -s "$E/train.json" ]] && [[ $(grep -c '"key":' "$E/train.json") -ge $i ]]; do
    if (( SECONDS>=limit )); then echo "Timed out at wave $i" >&2; exit 1; fi
    sleep 4
  done
  if [[ -s "$E/wave-$i/package.json" && -s "$E/wave-$i/factors.json" ]]; then continue; fi
  if ((i==9)); then
    d=${WIREVM_DATA:-../external-data/wirevm}/models
    mkdir -p "$d/vsa-scale-9"
    cp "$d/vsa-scale/training.pt" "$d/vsa-scale-9/training.pt"
  fi
  if ((i<12)); then
    CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 spark/scale-eval.sh "$i" factors
  else
    spark/scale-eval.sh "$i"
  fi
done
