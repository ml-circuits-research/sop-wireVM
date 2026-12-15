#!/usr/bin/env bash
# Resume after a reboot or a model evaluation failure without changing the paired design.
set -euo pipefail
P=experiments/e36_lexical
D=${WIREVM_DATA:-../external-data/wirevm}/e36
mkdir -p "$D"
exec 7>"$D/score.lock"
flock -n 7 || exit 1
exec >>"$D/score.log" 2>&1
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
trap 'echo "$?" >"$D/score.status"' EXIT
echo running >"$D/score.status"
for stage in 01 12 49; do
    date -Is
    CUDA_VISIBLE_DEVICES='' python -u "$P/snapshot.py" "$stage"
    CUDA_VISIBLE_DEVICES='' python -u "$P/free.py" "$stage" social 2
    CUDA_VISIBLE_DEVICES='' python -u "$P/blind.py" prepare "$stage"
    for arm in fixed learned; do
        tag="$arm-$stage"
        if [[ ! -s "$P/$tag-prior.json" ]]; then python -u "$P/prior.py" "$tag"; fi
    done
    CUDA_VISIBLE_DEVICES='' python -u "$P/free.py" "$stage" other 3
    CUDA_VISIBLE_DEVICES='' python -u "$P/compare.py" "$stage"
done
date -Is
