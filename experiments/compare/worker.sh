#!/usr/bin/env bash
# Pworker executes this script inside the host's exclusive GPU launcher.
set -eo pipefail
cd "$(dirname "$0")/../.."
stage=$1
source "$2/bin/activate"
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/editor:$PYTHONPATH" WIREVM_READER=rvss PYTHONUNBUFFERED=1
set -u
N=experiments/compare
out="$DR/compare/worker"
mkdir -p "$out"
exec {lease}>"$out/active.lock"
flock -n "$lease" || { echo 'Small-model job already running' >&2; exit 1; }
# This host uses soplang-nlu/tools/gpu-run.sh. Do not take its lock a second time.
test "$(cat /proc/self/oom_score_adj)" = 1000
test -n "${PYTORCH_CUDA_ALLOC_CONF:-}"
test -s "${SOP_GPU_JOBS:-/tmp/soplang-gpu-jobs}/$PPID" || { echo 'Expected the registered host launcher' >&2; exit 1; }
echo "wirevm start $stage"
case "$stage" in
    probe) : ;;
    check) python "$N/train.py" check ;;
    train)
        for arm in typed plain baseline; do
            echo "wirevm train $arm"
            python "$N/train.py" "$arm"
        done
        bash "$N/select.sh"
        ;;
    continue) python "$N/extend.py" ;;
    *) exit 2 ;;
esac
python "$N/worker_probe.py" "$stage"
echo "wirevm completed $stage"
