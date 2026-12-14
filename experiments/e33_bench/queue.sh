#!/usr/bin/env bash
# Extend the overnight plan without occupying training memory during the reviewer run.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
H=experiments/e33_bench
B=experiments/e31_breadth
Z=experiments/e28_scale
exec 9>"$D/e33/queue.lock"
flock -n 9 || exit 1
exec >>"$D/e33/queue.log" 2>&1
trap 'echo "$?" >"$D/e33/queue.status"' EXIT
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
echo waiting >"$D/e33/queue.status"
date -Is
for _ in $(seq 1 3600); do
    review=$(cat "$D/e30/review.status" 2>/dev/null || true)
    state=$(cat "$D/e29/run.status")
    if [[ "$review" == 0 ]]; then break; fi
    if [[ "$state" != waiting && "$state" != training && "$state" != evaluating && "$review" != running ]]; then exit 3; fi
    sleep 30
done
test "$(cat "$D/e30/review.status")" = 0
test "$(cat "$D/e31/mix.status")" = 0
test "$(cat "$D/e33/read.status")" = 0
test -s "$B/final/verified.json"
test "$(df -Pk "$D"|awk 'END {print $4}')" -gt 20971520
echo scoring >"$D/e33/queue.status"
date -Is
failure=0
python -u "$H/choices.py" || failure=1
echo evaluating >"$D/e33/queue.status"
date -Is
export CUDA_VISIBLE_DEVICES='' EVAL_JOBS=6
python -u "$H/last_word.py" wire6-8 wire12-8 point6-8 point12-8 circuit6-8 circuit12-8 || failure=1
date -Is
exit "$failure"
