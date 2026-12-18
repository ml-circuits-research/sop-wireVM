#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/../.."
source "$1/bin/activate"
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/augmentation:experiments/references:experiments/compare:experiments/editor:$PYTHONPATH" WIREVM_READER=rvss PYTHONUNBUFFERED=1
export R="$(realpath "$DR")/references-round" EVALUATORS=10
set -u
exec {lock}>"$R/active.lock"
flock -n "$lock"
test "$(cat /proc/self/oom_score_adj)" = 1000
test -n "$PYTORCH_CUDA_ALLOC_CONF"
test -s "${SOP_GPU_JOBS:-/tmp/soplang-gpu-jobs}/$PPID"
if [[ ${2:-} == referents ]]; then
  python -B experiments/world_context/referents.py
elif [[ ${2:-} == growth ]]; then
  python -B experiments/world_context/growth.py
elif [[ ${2:-} == steps ]]; then
  python -B experiments/world_context/steps.py
elif [[ ${2:-} == retained ]]; then
  python -B experiments/world_context/retention.py
elif [[ ${2:-} == compound ]]; then
  python -B experiments/world_context/continue_compound.py
else
  python -B experiments/world_context/experiment.py
fi
