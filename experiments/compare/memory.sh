#!/usr/bin/env bash
# Source after experiments/diagram_dialogue/env.sh with a fresh DR/compare.
set -euo pipefail
export PYTHONPATH="experiments/editor:$PYTHONPATH" WIREVM_READER=rvss
buffer=$(mktemp -d /dev/shm/wirevm-XXXXXXXX)
for arm in baseline typed plain; do
    mkdir -p "$buffer/$arm" "$DR/compare/$arm"
    ln -s "$buffer/$arm/wire.npz" "$DR/compare/$arm/wire.npz"
    if [[ $arm != baseline ]]; then
        ln -s "$buffer/$arm/language.npz" "$DR/compare/$arm/language.npz"
    fi
done
