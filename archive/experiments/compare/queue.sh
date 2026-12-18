#!/usr/bin/env bash
# Run from the repository root, after all checks and menu assembly.
set -euo pipefail
here=experiments/compare
bash "$here/select.sh" "${1:-14}" > "$DR/compare/select.log" 2>&1 &
selector=$!
trap 'kill "$selector" 2>/dev/null || true' ERR
for arm in typed plain baseline; do
    date
    test -s "$DR/compare/$arm/prepared.json"
    python -u "$here/train.py" "$arm" > "$DR/compare/fit-$arm.log" 2>&1
done
wait "$selector"
trap - ERR
python -u "$here/train.py" language > "$DR/compare/fit-language.log" 2>&1
python "$here/release.py" language manifest
date
