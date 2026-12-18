#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/../.."
source "$1/bin/activate"
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/references:experiments/compare:experiments/editor:$PYTHONPATH" WIREVM_READER=rvss
export R="$(realpath "$DR")/references-round" PYTHONUNBUFFERED=1 MKL_NUM_THREADS=1
set -u
if [[ "${2:-}" == --preflight ]]; then
  export CUDA_VISIBLE_DEVICES=''
  exec nice -n 15 python -B experiments/role-observations/fit_roles.py --preflight
fi
[[ $# == 1 ]]
exec {lock}>"$R/active.lock"
flock -n "$lock"
test "$(cat /proc/self/oom_score_adj)" = 1000
test -n "$PYTORCH_CUDA_ALLOC_CONF"
test -s "${SOP_GPU_JOBS:-/tmp/soplang-gpu-jobs}/$PPID"
exec python -B experiments/role-observations/fit_roles.py --pworker
