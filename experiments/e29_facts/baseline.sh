#!/usr/bin/env bash
# Identical knowledge panel before the added curriculum. Leave GPU to training.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
exec 9>"$D/e29/baseline.lock"
flock -n 9 || exit 1
exec >>"$D/e29/baseline.log" 2>&1
trap 'echo "$?" >"$D/e29/baseline.status"' EXIT
export CUDA_VISIBLE_DEVICES='' PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 EVAL_JOBS=4
echo waiting >"$D/e29/baseline.status"
for _ in $(seq 1 1080); do
    state=$(cat "$D/e28/paired.status")
    [[ "$state" == 0 ]] && break
    [[ "$state" == running ]] || exit 3
    sleep 30
done
test "$(cat "$D/e28/paired.status")" = 0
echo evaluating >"$D/e29/baseline.status"
python -u experiments/e29_facts/facts_test.py wire point circuit1
