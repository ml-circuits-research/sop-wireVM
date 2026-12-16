#!/usr/bin/env bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
B=experiments/e31_breadth
export CUDA_VISIBLE_DEVICES='' PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec 9>"$D/e31/mix.lock"
flock -n 9 || exit 1
exec >>"$D/e31/mix.log" 2>&1
trap 'echo "$?" >"$D/e31/mix.status"' EXIT
echo preparing >"$D/e31/mix.status"
python -u "$B/mix.py" prepare
while [[ $(cat "$D/e31/combined.status") == preparing ]];do sleep 10;done
test "$(cat "$D/e31/combined.status")" = 0
python -u "$B/mix.py" verify
python -u "$B/inventory.py" --final
