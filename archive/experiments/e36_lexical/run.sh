#!/usr/bin/env bash
set -eu
D=${WIREVM_DATA:-../external-data/wirevm}/e36
mkdir -p "$D"
exec 9>"$D/train.lock"
flock -n 9 || exit 1
exec >>"$D/train.log" 2>&1
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
trap 'echo "$?" >"$D/train.status"' EXIT
date -Is
echo running >"$D/train.status"
python -u experiments/e36_lexical/train.py
date -Is
