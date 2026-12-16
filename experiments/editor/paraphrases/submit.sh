#!/usr/bin/env bash
# From the sop-wireVM root, with the Python environment active. No API keys in task files.
set -euo pipefail
source experiments/diagram_dialogue/env.sh
export PWORKER_HOME="${PWORKER_HOME:-$(realpath ../.pworker-home)}"
folder=experiments/editor
name=$1
shift
node ../external/Ploinky-Worker/bin/pworker.mjs job run --purpose sop:editor-wording --name "$name" --cwd "$PWD" -- \
  env A="$(realpath "$DR/next/paraphrases")" DR="$DR" NX="$NX" WIREVM_CACHE="$WIREVM_CACHE" \
  SOPLANG_NLU_ROOT="$SOPLANG_NLU_ROOT" SOPWORLD_ROOT="$SOPWORLD_ROOT" WIREVM_EDITOR_VERSION=2 \
  PYTHONPATH="$folder:$folder/paraphrases:$PYTHONPATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HF_HUB_OFFLINE=1 \
  "$(which python)" -u "$@"
