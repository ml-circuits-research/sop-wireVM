#!/usr/bin/env bash
# One fixed sequence, with generation running on CPU only.
set -euo pipefail
Z=experiments/e28_scale
Y=experiments/e29_facts
D=${WIREVM_DATA:-../external-data/wirevm}
exec 8>"$D/e29/run.lock"
flock -n 8 || exit 1
exec >>"$D/e29/run.log" 2>&1
trap 'echo "$?" >"$D/e29/run.status"' EXIT
echo waiting >"$D/e29/run.status"
date -Is
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
# Never start on a partial or failed paired run.
for i in $(seq 1 1080); do
    state=$(cat "$D/e28/paired.status")
    [[ "$state" == 0 ]] && break
    [[ "$state" == running ]] || exit 3
    pgrep -f '^python -u experiments/e28_scale/paired.py$' >/dev/null || { sleep 2; test "$(cat "$D/e28/paired.status")" = 0; break; }
    sleep 30
done
test "$(cat "$D/e28/paired.status")" = 0
test "$(cat "$D/e28/circuits.status")" = 0
test "$(df -Pk "$D" | awk 'END {print $4}')" -gt 12582912
test -s "$D/e28/paired/point-focused/chat.zip"
test -s "$D/e28/paired/wire-focused/chat.zip"
test -s "$Y/extra.json"
while [[ "$(cat "$D/e31/mix.status")" == preparing ]]; do sleep 15; done
test "$(cat "$D/e31/mix.status")" = 0
test -s experiments/e31_breadth/final/verified.json
python "$Y/check.py"
python -c 'import json; assert len(json.load(open("experiments/e29_facts/sources.json")))==31'
echo training >"$D/e29/run.status"
date -Is
CUDA_VISIBLE_DEVICES='' EVAL_JOBS=5 python -u "$Z/assess.py" wire point >"$D/e29/base-assess.log" 2>&1 &
assessment=$!
timeout --kill-after=60 18h python -u experiments/e31_breadth/mix.py train
echo evaluating >"$D/e29/run.status"
bash experiments/e30_review/run.sh &
review=$!
wait "$assessment"
export CUDA_VISIBLE_DEVICES='' EVAL_JOBS=5
python -u "$Z/assess.py" wire12-8 point12-8 circuit6-8 wire6-8 point6-8 circuit12-8
python -u "$Y/facts_test.py" wire12-8 point12-8 circuit6-8 wire6-8 point6-8 circuit12-8
wait "$review"
date -Is
