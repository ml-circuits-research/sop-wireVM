#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/../.."
source "$2/bin/activate"
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH" WIREVM_READER=rvss PYTHONUNBUFFERED=1
export R="$(realpath "$DR")/references-round"
set -u
exec {lock}>"$R/active.lock"
flock -n "$lock"
test "$(cat /proc/self/oom_score_adj)" = 1000
test -n "$PYTORCH_CUDA_ALLOC_CONF"
test -s "${SOP_GPU_JOBS:-/tmp/soplang-gpu-jobs}/$PPID"
case "$1" in
    audit) python experiments/references/decision_audit.py ;;
    *) exit 2 ;;
esac
