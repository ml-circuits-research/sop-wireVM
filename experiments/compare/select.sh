#!/usr/bin/env bash
set -euo pipefail
here=experiments/compare
for arm in typed plain baseline; do
    for name in toolVSS wireVSS; do
        python -u "$here/development.py" "$arm" "$name" "${1:-14}"
    done
    python "$here/release.py" "$arm" manifest
done
