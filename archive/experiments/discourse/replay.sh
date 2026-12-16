#!/bin/bash
set -euo pipefail
export D=experiments/discourse
export E=${E:-../external-data/wirevm/discourse}
export WIREVM_CACHE="$E/cache" WIREVM_READER=rvss
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export PYTHONPATH=".:$D" CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$WIREVM_CACHE"
python "$D/audit.py"
python "$D/source.py"
if [[ ${1:-} == --fit ]]; then
  OMP_NUM_THREADS=4 "${FIT_PYTHON:-python}" "$D/fit.py"
fi
python "$D/score.py"
