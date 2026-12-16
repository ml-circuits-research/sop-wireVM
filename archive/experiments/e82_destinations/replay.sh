#!/bin/bash
set -euo pipefail
export D=experiments/e82_destinations E82=${E82:-../external-data/wirevm/e82}
export PYTHONPATH=".:$D" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export WIREVM_CACHE="$E82/cache" SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
mkdir -p "$E82"
python "$D/observations.py" prepare read
if [[ ${1:-} == --fit ]]; then python "$D/train.py"; fi
python "$D/score.py"
