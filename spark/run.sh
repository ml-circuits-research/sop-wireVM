#!/usr/bin/env bash
# Text in, text out (DS33) on the DGX Spark: build the datasets, train, measure. Every step can be run alone.
# Run from the sop-wirevm checkout, inside the PyTorch container (spark/README.md), with the checkouts beside it.
set -euo pipefail
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export SOPWORLD_ROOT=${SOPWORLD_ROOT:-../soplang-words-lib}
JOBS=${JOBS:-16}                    # soplang-nlu reader processes at once (20 CPU cores; leave some for the rest)
SIZE=${SIZE:-small}                 # tiny | small | base | large (wirevm/wirelm.py)
STORIES=${STORIES:-200000}          # how many TinyStories to read (all: about 2.7 million)
step=${1:-all}

if [[ $step == all || $step == data ]]; then
  python3 -m wirevm.textdata build --name text-v1 --gsm8k ../grade-school-math/grade_school_math/data --jobs "$JOBS"
  python3 spark/prepare-tinystories.py --out runs/corpora/tinystories-train.jsonl --limit "$STORIES"
  python3 -m wirevm.textdata build --name stories-v1 --corpus runs/corpora/tinystories-train.jsonl \
      --licence CDLA-Sharing-1.0 --jobs "$JOBS"
fi
if [[ $step == all || $step == train ]]; then
  # 1. the way back: circuit -> text, on every reading
  python3 -m wirevm.wirelm train --data stories-v1 --tasks realize --size "$SIZE" --epochs 3 --out runs/wirelm/realize-$SIZE
  # 2. a language model over wires: stories as sequences of circuits
  python3 -m wirevm.wirelm train --data stories-v1 --tasks document --size "$SIZE" --epochs 2 --out runs/wirelm/stories-$SIZE
  # 3. problems: worked solutions with tool calls, and GSM8K questions as documents
  python3 -m wirevm.wirelm train --data text-v1 --tasks explain,document --size "$SIZE" --epochs 20 --out runs/wirelm/explain-$SIZE
fi
if [[ $step == all || $step == eval ]]; then
  mkdir -p experiments/e9_text
  python3 -m wirevm.wirelm eval --data stories-v1 --model runs/wirelm/realize-$SIZE --limit 1000 > experiments/e9_text/spark-realize-$SIZE.json
  python3 -m wirevm.wirelm eval --data stories-v1 --model runs/wirelm/stories-$SIZE --limit 1000 > experiments/e9_text/spark-stories-$SIZE.json
  python3 -m wirevm.wirelm eval --data text-v1 --model runs/wirelm/explain-$SIZE --limit 800 > experiments/e9_text/spark-explain-$SIZE.json
  cat experiments/e9_text/spark-*-$SIZE.json
fi
