#!/usr/bin/env bash
# One foreground process for a scheduler. Resume automatically from the last
# validated data and optimizer checkpoint. Keep the public site untouched here.
set -eo pipefail
cd "$(dirname "$0")/../.."
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/editor:$PYTHONPATH"
export LLAMA_SLOTS="${LLAMA_SLOTS:-16}"
set -u
run="$DR/compare/continued"
mkdir -p "$run/language"
exec 9>"$run/language/training.lock"
flock -n 9 || { echo 'A training job already holds this release lock.' >&2; exit 1; }
python -u experiments/compare/language.py
python experiments/compare/package_selected.py --language
env DR="$run/verification" python -u experiments/compare/evaluate.py toolLLM "$LLAMA_SLOTS"
echo "Staged and tested $run/verification/docs"
