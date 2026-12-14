#!/usr/bin/env bash
set -euo pipefail
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export WIREVM_READER=spacy-direct
export SOP_NLU_SYNTAX_MODEL=${SOP_NLU_SYNTAX_MODEL:-en_core_web_lg}
export PYTHONPATH=.:${PYTHONPATH:-}
D=${WIREVM_DATA:-../external-data/wirevm}
run=${RUN:-fields}
M=$D/models/$run
R=experiments/e9_text/$run
data=soda-spacy-v1,smoltalk-spacy-v1,stories-spacy-v1
modes=(wireVSS circuitVSS)
case "$run" in
  fields) args=(--fields) ;;
  spacy-v1) args=(--offset-only); modes+=(text) ;;
  ordered) args=(--ordered --dim 512) ;;
  linked) args=(--dim 512) ;;
  linked-1024|linked-2048|linked-4096) args=(--dim "${run#linked-}") ;;
  *) echo "Unknown run $run" >&2; exit 2 ;;
esac
mkdir -p "$M" "$R"
step=${1:-all}
if [[ $step == all || $step == decodeNL ]]; then
  if [[ $run == fields || $run == spacy-v1 ]]; then
    if [[ $run == fields ]]; then
      python3 -m wirevm.literals --data "$data" --out "$M/literals.zip" > "$R/literals.json"
    else
      python3 -m wirevm.lexicon --data soda-spacy-v1 --out "$M/dictionary.zip" > "$R/dictionary.json"
    fi
    python3 -m wirevm.decode_nl --data soda-spacy-v1 --epochs 4 --out "$M/decodeNL.zip" > "$R/decodeNL.json"
  else
    cp "$D/models/spacy-v1/"{dictionary,decodeNL}.zip "$M/"
  fi
fi
if [[ $step == all || $step == predict ]]; then
  for mode in "${modes[@]}"; do
    if [[ $run == fields ]]; then
      dim=2048
      if [[ $mode == circuitVSS ]]; then dim=4096; fi
      args=(--fields --dim "$dim")
    fi
    python3 -m wirevm.vss --data "$data" --epochs "${EPOCHS:-1}" --int8 "${args[@]}" \
      --modes "$mode" --out "$M" > "$R/$mode.json"
    cat "$R/$mode.json"
  done
fi
if [[ $step == all || $step == search ]]; then
  python3 -m wirevm.chat --models "$M" --data "$data" --jobs "${JOBS:-16}" > "$R/search.json"
fi
if [[ $step == free ]]; then
  for mode in wireVSS circuitVSS searchVSS; do
    python3 experiments/e9_text/free.py --models "$M" --strategy "$mode" > "$R/free-$mode.json"
  done
fi

if [[ $step == recovery && $run == fields ]]; then
  E=experiments/e9_text
  python3 "$E/novelty.py" > "$M/novelty.json"
  for mode in wireVSS circuitVSS; do
    python3 "$E/composition.py" --models "$M" --mode "$mode" > "$R/compose-$mode.json"
    python3 "$E/repeated.py" --models "$M" --mode "$mode" > "$R/repeat-$mode.json"
  done
  python3 "$E/composition.py" --models "$M" --mode circuitVSS --first-pass > "$R/compose-first-pass.json"
fi
