#!/bin/bash
set -eu
F=experiments/e13_dialogue
G=experiments/e14_pairs
I=experiments/e16_transfer
model=$1
dest=$2
mkdir -p "$dest"
pids=()
for p in fresh long short;do
  case "$p" in fresh) folder=$I;; long) folder=$G;; short) folder=$F;; esac
  for mode in greedy search; do
    node "$I/panel.mjs" "$model" rvss "$folder" "$mode" "$dest/$p-$mode.json" &
    pids+=($!)
  done
done
for p in "${pids[@]}";do wait "$p";done
