#!/bin/bash
set -euo pipefail
D=experiments/e79_prior_statement
export PYTHONPATH=".:$D:experiments/e78_answers:experiments/e73_grounding:experiments/e72_support:experiments/e70_semantics:experiments/e54_expect"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python "$D/contexts.py"
if [[ ${1:-} == --fit ]]; then
    python "$D/train_pair.py"
fi
python "$D/score_pair.py"
python "$D/capacity.py"
