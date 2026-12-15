#!/bin/bash
set -euo pipefail
export D=experiments/e78_answers
export PYTHONPATH=".:$D:experiments/e73_grounding:experiments/e72_support:experiments/e54_expect"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
if [[ ${1:-} == --collect ]]; then
    python "$D/collect_answers.py"
fi
python "$D/probe_answers.py"
python "$D/aligned.py"
