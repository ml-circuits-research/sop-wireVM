#!/usr/bin/env bash
set -euo pipefail
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export WIREVM_READER=spacy-direct SOP_NLU_SYNTAX_MODEL=en_core_web_lg
export PYTHONPATH=.:${PYTHONPATH:-}
D=${WIREVM_DATA:-../external-data/wirevm}
E=experiments/e10_chat
base=everyday-spacy-v1,dialogue-memory,dialogue-service,dialogue-writing,dialogue-social
all=$base,instruct-rephrase,instruct-questions,instruct-constraints,instruct-advice
specialist=${base#*,},dialogue-website,dialogue-limits
case "${1:-}" in
  input)
    python3 spark/select-dialogue.py
    python3 spark/assistant-data.py
    python3 spark/select-instructions.py
    for name in ${all//,/ }; do
      licence=Apache-2.0
      if [[ $name == dialogue-* ]]; then licence=original; fi
      python3 -m wirevm.textdata build --name "$name" --dialogues "$D/${name%-spacy-v1}.jsonl" --licence "$licence" --jobs "${JOBS:-12}"
    done
    python3 spark/scope-data.py
    python3 spark/context-data.py
    python3 spark/follow-data.py
    for name in dialogue-website dialogue-limits dialogue-context dialogue-current dialogue-follow; do
      licence=original
      if [[ $name == dialogue-limits ]]; then licence=Apache-2.0; fi
      python3 -m wirevm.textdata build --name "$name" --dialogues "$D/$name.jsonl" --licence "$licence" --jobs "${JOBS:-12}"
    done
    exit ;;
esac
data=$base
case "${1:-}" in
  first) M=$D/models/assistant; R=$E; args=(--epochs 15) ;;
  summary) M=$D/models/assistant2; R=$E/summary; args=(--epochs 20 --summary --dropout .25 --save-every 5) ;;
  meaning) M=$D/models/assistant3; R=$E/meaning; args=(--epochs 18 --summary --dropout .18 --mix .28 --meaning --save-every 6) ;;
  follow) M=$D/models/assistant-follow; R=$E/follow; data=$specialist,dialogue-context,dialogue-current,dialogue-follow
    args=(--epochs 7 --summary --meaning --save-every 7 --lr .00015 --dropout .23 --mix .12 --init "$D/models/assistant-context/assistant.zip" --min-freq 2 --copy-ratio .8) ;;
  context) M=$D/models/assistant-context; R=$E/context; data=$specialist,dialogue-context,dialogue-current
    args=(--epochs 6 --summary --meaning --save-every 3 --lr .00018 --dropout .2 --mix .20 --init "$D/models/assistant-copy/assistant.zip" --min-freq 2 --copy-ratio .8) ;;
  copy) M=$D/models/assistant-copy; R=$E/copy; data=$specialist
    args=(--epochs 9 --summary --meaning --save-every 3 --lr .00022 --dropout .18 --mix .35 --init "$D/models/assistant3/assistant.zip" --min-freq 2 --copy-ratio .8) ;;
  scope) M=$D/models/assistant-site; R=$E/scope; data=$specialist
    args=(--epochs 9 --summary --meaning --save-every 3 --lr .00022 --dropout .18 --mix .35 --init "$D/models/assistant3/assistant.zip" --min-freq 2) ;;
  fit) M=$D/models/assistant-fit; R=$E/fit; data=everyday-spacy-v1
    args=(--epochs 60 --summary --meaning --save-every 10 --lr .00032 --init "$D/models/assistant3/assistant.zip" --batch 16 --min-freq 1) ;;
  expanded) M=$D/models/assistant4; R=$E/expanded; data=$all
    args=(--epochs 6 --summary --dropout .14 --meaning --save-every 1 --lr .00028 --init "$D/models/assistant3/assistant.zip" --batch 20 --min-freq 5) ;;
  *) echo "Use input, first, summary, meaning, scope, copy, context, follow, fit or expanded" >&2; exit 2 ;;
esac
mkdir -p "$M" "$R"
case "${2:-all}" in
  train|all)
    if [[ $1 == first ]]; then
      python3 -m wirevm.decode_nl --data everyday-spacy-v1,dialogue-memory,dialogue-social,dialogue-service,dialogue-writing --epochs 15 --out "$M/decodeNL.zip" > "$R/decodeNL.json"
    else
      cp "$D/models/assistant/decodeNL.zip" "$M/"
    fi
    if [[ $1 == meaning ]]; then
      python3 -c 'from wirevm.utterance import export,Path; import sys; export(Path(sys.argv[1]))' "$M"
    elif [[ $1 == expanded || $1 == fit || $1 == scope || $1 == copy || $1 == context || $1 == follow ]]; then
      cp "$D/models/assistant3/utterance.zip" "$M/"
    fi
    if [[ $1 == first || $1 == expanded || $1 == scope || $1 == copy || $1 == context || $1 == follow ]]; then
      python3 spark/meanings.py --data "$data" --out "$M/semantics.npz" > "$R/semantics.json"
    else
      cp "$D/models/assistant/semantics.npz" "$M/"
    fi
    python3 -m wirevm.assistant --data "$data" --models "$M" --report "$R/train.json" "${args[@]}" ;;
esac
case "${2:-all}" in
  eval|all)
    python3 "$E/factors.py" --models "$M" --data "$data" > "$R/factors.json"
    if [[ $1 == fit ]]; then
      python3 "$E/recall.py" --models "$M" --data "$data" > "$R/recall.json"
      exit
    fi
    python3 "$E/dialogue.py" --models "$M" > "$R/dialogue.json"
    python3 "$E/audit.py" "$R/dialogue.json" > "$R/stages.json"
    python3 "$E/dialogue.py" --models "$M" --suite "$E/transfer.csv" > "$R/transfer.json"
    python3 "$E/audit.py" "$R/transfer.json" > "$R/transfer-stages.json"
    python3 "$E/dialogue.py" --models "$M" --suite "$E/site.csv" > "$R/site.json"
    python3 "$E/audit.py" "$R/site.json" > "$R/site-stages.json"
    python3 "$E/diagnose.py" --models "$M" --data "$base" > "$R/diagnose.json"
    python3 "$E/recall.py" --models "$M" --data "$data" > "$R/recall.json" ;;
esac
