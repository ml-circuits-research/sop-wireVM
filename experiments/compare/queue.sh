#!/usr/bin/env bash
# Start in the repository root after the three dry runs and complete release checks.
set -euo pipefail
here=experiments/compare
for arm in typed plain baseline language; do
    date
    if [[ $arm != language ]]; then
        test -s "$DR/compare/$arm/prepared.json"
    fi
    python -u "$here/train.py" "$arm" > "$DR/compare/fit-$arm.log" 2>&1
    python "$here/release.py" "$arm" manifest
done
date
