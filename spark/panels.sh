#!/usr/bin/env bash
# Test compact chat distributions without a lookup service or VM tool calls.
set -euo pipefail
export PYTHONPATH=.:${PYTHONPATH:-}
export WIREVM_READER=spacy-direct SOP_NLU_SYNTAX_MODEL=en_core_web_lg
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
D=${WIREVM_DATA:-../external-data/wirevm}
E=experiments/e10_chat
name=${1:?specify the evaluation directory}
M=$D/models/${2:?specify the model directory}
R=$E/$name
mkdir -p "$R"
zip=$D/models/chat-$name.zip
python3 -m wirevm.distribution "$M" "$zip" >"$R/package.json"
for suite in follow sessions site transfer; do
  out=$suite
  stage=$suite-stages
  if [[ $suite == sessions ]]; then out=dialogue; stage=stages; fi
  python3 "$E/dialogue.py" --models "$zip" --suite "$E/$suite.csv" >"$R/$out.json"
  python3 "$E/audit.py" "$R/$out.json" >"$R/$stage.json"
done
