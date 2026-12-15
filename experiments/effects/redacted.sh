#!/bin/bash
# Run after sourcing experiments/effects/env.sh from the repository root.
set -euo pipefail
: "${P:?}" "${A:?}"
export A="$A/redacted"
export EFFECT_REPORT="$A"
mkdir -p "$A"
CUDA_VISIBLE_DEVICES="${EFFECT_GPU:-0}" python "$P/automatic.py" train
python "$P/automatic.py" dev test
for file in automatic-fit.json dev-decisions.json test-decisions.json; do
    cmp "$P/$file" "$A/$file"
done
echo 'Training signals, weights and both prediction sets match the original run byte for byte.'
