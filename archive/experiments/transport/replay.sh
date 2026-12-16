#!/bin/bash
set -euo pipefail
export D=experiments/discourse X=experiments/transport
export E=${E:-../external-data/wirevm/discourse} Y=${Y:-../external-data/wirevm/transport}
export WIREVM_CACHE="$E/cache" WIREVM_READER=rvss
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export PYTHONPATH=".:$X:$D" CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$Y"
python "$X/reserve.py"
if [[ ${1:-} == --fit ]]; then
  OMP_NUM_THREADS=6 "${FIT_PYTHON:-python}" "$X/learn.py"
fi
for split in dev test; do
  python "$X/measure.py" "$split"
done
python "$X/verify.py"
