#!/usr/bin/env bash
# Text in, text out (DS33) on the DGX Spark, in the order of spark/README.md. Every step can be run alone:
#   spark/run-token.sh data | base | domain | eval
# Run from the sop-wirevm checkout, inside the PyTorch container, with the other checkouts beside it.
set -euo pipefail
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export SOPWORLD_ROOT=${SOPWORLD_ROOT:-../soplang-words-lib}
JOBS=${JOBS:-16}          # soplang-nlu reader processes at once (the Spark has 20 CPU cores)
SIZE=${SIZE:-small}       # tiny | small | base | large (wirevm/wirelm.py)
LIMIT=${LIMIT:-200000}    # conversations or texts taken from each corpus; raise it once the first run is measured
EPOCHS=${EPOCHS:-2}
step=${1:-base}
C=../external-data/wirevm/token

if [[ $step == all || $step == data ]]; then
  # The base: everyday conversation and common sense, and simple texts for fluency.
  python3 spark/prepare-corpus.py soda allenai/soda --out $C/soda.jsonl --limit "$LIMIT"
  python3 spark/prepare-corpus.py messages HuggingFaceTB/smol-smoltalk --out $C/smoltalk.jsonl --limit "$LIMIT"
  python3 spark/prepare-corpus.py text roneneldan/TinyStories --out $C/tinystories.jsonl --limit "$LIMIT"
  python3 -m wirevm.textdata build --name soda-v1 --dialogues $C/soda.jsonl --licence CC-BY-4.0 --jobs "$JOBS"
  python3 -m wirevm.textdata build --name smoltalk-v1 --dialogues $C/smoltalk.jsonl --licence Apache-2.0 --jobs "$JOBS"
  python3 -m wirevm.textdata build --name stories-v1 --corpus $C/tinystories.jsonl --licence CDLA-Sharing-1.0 --jobs "$JOBS"
  # A domain with tools: worked solutions of word problems, with their tool calls.
  python3 -m wirevm.textdata build --name text-v1 --gsm8k ../external-data/grade-school-math/grade_school_math/data --jobs "$JOBS"
fi
if [[ $step == all || $step == base ]]; then
  python3 -m wirevm.wirelm train --data soda-v1,smoltalk-v1,stories-v1 --tasks dialogue,document --size "$SIZE" \
      --epochs "$EPOCHS" --out ../external-data/wirevm/wirelm/base-$SIZE
  python3 -m wirevm.wirelm train --data soda-v1,smoltalk-v1,stories-v1,text-v1 --tasks realize --size "$SIZE" \
      --epochs 1 --out ../external-data/wirevm/wirelm/realize-$SIZE
fi
if [[ $step == all || $step == domain ]]; then
  # Fine-tuning: the base model learns the tool calls of one domain, with half of what it trains on replayed
  # from the conversations it learned first, so that it keeps its fluency (DS33, section 10).
  python3 -m wirevm.wirelm train --data text-v1 --tasks explain,document --init ../external-data/wirevm/wirelm/base-$SIZE \
      --replay soda-v1,smoltalk-v1,stories-v1 --replay-tasks dialogue,document --replay-share 0.5 \
      --epochs 10 --out ../external-data/wirevm/wirelm/domain-$SIZE
fi
if [[ $step == all || $step == eval ]]; then
  mkdir -p experiments/e9_text
  python3 -m wirevm.wirelm eval --data soda-v1,smoltalk-v1,stories-v1 --model ../external-data/wirevm/wirelm/base-$SIZE --limit 500 \
      > experiments/e9_text/spark-base-$SIZE.json
  python3 -m wirevm.wirelm eval --data soda-v1,stories-v1,text-v1 --model ../external-data/wirevm/wirelm/realize-$SIZE --limit 1000 \
      > experiments/e9_text/spark-realize-$SIZE.json
  # the domain model on the domain and on the conversations: what it learned, and what it kept
  python3 -m wirevm.wirelm eval --data text-v1,soda-v1,smoltalk-v1,stories-v1 --model ../external-data/wirevm/wirelm/domain-$SIZE --limit 500 \
      > experiments/e9_text/spark-domain-$SIZE.json
  cp datasets/*-v1.json experiments/e9_text/ 2>/dev/null || true
  cat experiments/e9_text/spark-*-$SIZE.json
fi
