#!/usr/bin/env bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
B=experiments/e31_breadth
export CUDA_VISIBLE_DEVICES='' PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec 9>"$D/e31/combined.lock"
flock -n 9 || exit 1
exec >>"$D/e31/combined.log" 2>&1
trap 'echo "$?" >"$D/e31/combined.status"' EXIT
echo preparing >"$D/e31/combined.status"
python -u "$B/combined.py" prepare
python -u "$B/combined.py" verify
