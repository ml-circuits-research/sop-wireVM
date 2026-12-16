#!/bin/bash
set -eu
source experiments/trajectory/readers.sh
export OMP_NUM_THREADS=2
direct_read() {
    TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$BASE/direct-cache" "$@"
}
direct_read python "$J/read_binders.py" rvss direct &
prior=$!
export B="$BASE/direct"
(
    direct_read "${FIT_PYTHON:-python}" "$J/read_binders.py" direct fit
    direct_read python "$J/read_binders.py" direct direct
    python "$J/read_binders.py" direct rvss
) &
binder=$!
direct_read python "$J/prefixes.py" train dev test
CUDA_VISIBLE_DEVICES=0 python "$J/learn.py" train --views trajectory
wait "$prior"
wait "$binder"
export B="$BASE"
CUDA_VISIBLE_DEVICES=0 python "$J/cross_reader.py"
