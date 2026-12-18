#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/../.."
source "$1/bin/activate"
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH" WIREVM_READER=rvss PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export R="$(realpath "$DR")/references-round"
set -u
exec {lock}>"$R/active.lock"
flock -n "$lock"
test "$(cat /proc/self/oom_score_adj)" = 1000
test -n "$PYTORCH_CUDA_ALLOC_CONF"
test -s "${SOP_GPU_JOBS:-/tmp/soplang-gpu-jobs}/$PPID"
for variant in control separate linked;do
    test -s "$R/$variant.json"
done
python experiments/references/selected_audit.py 731
