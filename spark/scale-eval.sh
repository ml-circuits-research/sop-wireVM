#!/usr/bin/env bash
# Snapshot only atomic completed checkpoints and run the fixed chat panels, without answer retrieval.
set -euo pipefail
export PYTHONPATH=.:${PYTHONPATH:-} WIREVM_READER=spacy-direct SOP_NLU_SYNTAX_MODEL=en_core_web_lg
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
D=${WIREVM_DATA:-../external-data/wirevm}
E=experiments/e11_scale
S=experiments/e10_chat
checkpoint=${1:?pass the completed wave count}
source_dir=$D/models/vsa-scale
models=$D/models/vsa-scale-$checkpoint
out=$E/wave-$checkpoint
mkdir -p "$models" "$out"
cp "$source_dir/assistant.zip" "$source_dir/decodeNL.zip" "$models/"
python3 -m wirevm.distribution "$models" "$D/models/chat-vsa-$checkpoint.zip" >"$out/package.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["epoch"]==int(sys.argv[2])' "$out/package.json" "$checkpoint"
python3 "$S/factors.py" --models "$models" --data everyday-spacy-v1,dialogue-memory,dialogue-follow >"$out/factors.json"
if [[ ${2:-all} == factors ]]; then exit; fi
for suite in sessions follow site transfer; do
  stem=$suite
  trace=$suite-stages
  if [[ $suite == sessions ]]; then stem=dialogue; trace=stages; fi
  python3 "$S/dialogue.py" --models "$D/models/chat-vsa-$checkpoint.zip" --suite "$S/$suite.csv" >"$out/$stem.json"
  python3 "$S/audit.py" "$out/$stem.json" >"$out/$trace.json"
done
python3 "$S/recall.py" --models "$models" --data everyday-spacy-v1,dialogue-memory,dialogue-follow >"$out/recall.json"
