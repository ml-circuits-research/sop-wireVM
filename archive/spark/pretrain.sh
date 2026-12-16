#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH=.:${PYTHONPATH:-}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
D=${WIREVM_DATA:-../external-data/wirevm}
E=experiments/e11_scale
M=$D/models/vsa-scale
mkdir -p "$M" "$E"
if [[ ! -s "$M/vocab.json" ]]; then python3 spark/vsa-lex.py > "$E/vocabulary.json"; fi
cp "$D/models/assistant/decodeNL.zip" "$M/decodeNL.zip"
data=soda-spacy-v1,everyday-spacy-v1,stories-spacy-v1,smoltalk-spacy-v1
for ((i=0;i<30;i++)); do
  data+=$(printf ',scale-soda-%04d' "$i")
  case $i in
    2) data+=,instruct-questions ;;
    5) data+=,instruct-advice ;;
    12) data+=,instruct-constraints ;;
    19) data+=,instruct-rephrase ;;
  esac
done
data+=,dialogue-memory,dialogue-social,dialogue-writing,dialogue-service,dialogue-website,dialogue-context,dialogue-current,dialogue-follow
python3 -m wirevm.stream --data "$data" --models "$M" --report "$E/train.json" "$@"
python3 -m wirevm.distribution "$M" "$D/models/chat-vsa-scale.zip" > "$E/package.json"
