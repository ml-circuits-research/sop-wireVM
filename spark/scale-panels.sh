#!/usr/bin/env bash
# Confirm a selected snapshot on all development and transfer panels.
set -euo pipefail
export PYTHONPATH=.:${PYTHONPATH:-} WIREVM_READER=spacy-direct SOP_NLU_SYNTAX_MODEL=en_core_web_lg
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
D=${WIREVM_DATA:-../external-data/wirevm}
S=experiments/e10_chat
run=${1:?choose a snapshot, e.g. matched-8}
out=experiments/e11_scale/$run
for suite in sessions follow site transfer; do
  stem=$suite
  trace=$suite-stages
  if [[ $suite == sessions ]]; then stem=dialogue; trace=stages; fi
  python3 "$S/dialogue.py" --models "$D/models/chat-$run.zip" --suite "$S/$suite.csv" >"$out/$stem.tmp"
  mv "$out/$stem.tmp" "$out/$stem.json"
  python3 "$S/audit.py" "$out/$stem.json" >"$out/$trace.tmp"
  mv "$out/$trace.tmp" "$out/$trace.json"
  echo "$run $suite"
done
