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
generate_panel(){
    local stage=$1 mode=$2 arm tag
    for arm in fixed learned; do
        tag="$arm-$stage"
        if [[ ! -s "$D/$tag-$mode.json" ]]; then
            python -u "$P/batch.py" "$tag" "$mode"
            mv "$D/$tag-$mode-batch.json" "$D/$tag-$mode.json"
        fi
    done
}
if [[ $# -eq 0 ]]; then set -- 01 12 49; fi
for stage in "$@"; do
    date -Is
    CUDA_VISIBLE_DEVICES='' python -u "$P/snapshot.py" "$stage"
    generate_panel "$stage" social
    CUDA_VISIBLE_DEVICES='' python -u "$P/blind.py" prepare "$stage"
    for arm in fixed learned; do
        tag="$arm-$stage"
        if [[ ! -s "$P/$tag-prior.json" ]]; then python -u "$P/prior.py" "$tag"; fi
    done
    generate_panel "$stage" other
    CUDA_VISIBLE_DEVICES='' python -u "$P/free.py" "$stage" other 1
    CUDA_VISIBLE_DEVICES='' python -u "$P/compare.py" "$stage"
    if [[ "$stage" == 12 ]]; then
        until [[ -s "$P/judgment-12.json" ]]; do
            test "$(cat "$D/judge.status")" = running || exit 3
            sleep 30
        done
        python -u "$P/decision.py"
    fi
done
date -Is
