#!/usr/bin/env bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}/e37
mkdir -p "$D"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 CUDA_VISIBLE_DEVICES='' WIREVM_CACHE="$D/readings"
exec 9>"$D/run.lock"
flock -n 9 || exit 1
echo running >"$D/run.status"
trap 'echo "$?" >"$D/run.status"' EXIT
for seed in 1 2; do
    nice -n 10 python -u experiments/e37_planning/planner.py step "$seed" >"$D/step-$seed.log" 2>&1 &
    step=$!
    nice -n 10 python -u experiments/e37_planning/planner.py plan "$seed" >"$D/plan-$seed.log" 2>&1 &
    plan=$!
    wait "$step"
    wait "$plan"
done
python experiments/e37_planning/report.py
