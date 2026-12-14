#!/usr/bin/env bash
# Unpack the distribution in isolation. Only the scorer reads the training split.
set -euo pipefail
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export WIREVM_READER=spacy-direct
export SOP_NLU_SYNTAX_MODEL=${SOP_NLU_SYNTAX_MODEL:-en_core_web_lg}
export PYTHONPATH=.:${PYTHONPATH:-}
M=${WIREVM_DATA:-../external-data/wirevm}/models/fields
R=experiments/e9_text/fields
E=experiments/e9_text
mkdir -p "$M/probes" "$R"
for mode in wireVSS circuitVSS; do
  python3 spark/package-chat.py --models "$M" --strategy "$mode" --out "$M/chat-$mode.zip" > "$R/package-$mode.json"
  python3 -m zipfile -e "$M/chat-$mode.zip" "$M/probes/$mode"
  (cd "$M/probes/$mode" && sha256sum -c SHA256SUMS)
done
for mode in wireVSS circuitVSS searchVSS; do
  model=$mode
  if [[ $mode == searchVSS ]]; then model=wireVSS; fi
  python3 "$E/free.py" --models "$M/probes/$model" --strategy "$mode" --keep-sop > "$M/probes/$mode.json"
done
python3 "$E/novelty.py" --generated "$M/probes" > "$R/generated.json"
