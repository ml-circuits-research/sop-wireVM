#!/usr/bin/env bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
Y=experiments/e29_facts
exec 8>"$D/e29/trajectory.lock"
flock -n 8 || exit 1
exec >>"$D/e29/trajectory.log" 2>&1
trap 'echo "$?" >"$D/e29/trajectory.status"' EXIT
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
for e in 1 4 8; do
    echo waiting-"$e" >"$D/e29/trajectory.status"
    until [[ -f "$D/e29/blend/progress.json" ]] && grep -q "\"epoch\": $e," "$D/e29/blend/progress.json"; do
        [[ $(cat "$D/e29/run.status") == training ]] || exit 3
        sleep 45
    done
    echo scoring-"$e" >"$D/e29/trajectory.status"
    date -Is
    test -f "$D/e29/blend/dev-$e.json" || nice -n 15 python -u "$Y/trajectory.py" "$e"
    for depth in 6 12;do
        test -f experiments/e34_reversible/angles-point$depth-$e.json ||
          nice -n 15 python -u experiments/e34_reversible/angles.py "$D/models/e29/point$depth/$e"
    done
    date -Is
done
