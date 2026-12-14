#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH=".${PYTHONPATH:+:${PYTHONPATH}}"
export RUN=${RUN:-fields}

prepare_chat() {
  spark/fetch-chat.sh
  WIREVM_READER=spacy-direct spark/chat-data.sh
}

train_base() {
  if [[ $RUN != fields && $RUN != spacy-v1 ]]; then
    RUN=spacy-v1 spark/train-chat.sh decodeNL
  fi
  spark/train-chat.sh decodeNL
  spark/train-chat.sh predict
}

evaluate_chat() {
  spark/train-chat.sh search
  spark/train-chat.sh free
  if [[ $RUN == fields ]]; then
    spark/train-chat.sh recovery
    spark/check-composition.sh
  elif [[ $RUN != spacy-v1 ]]; then
    python3 experiments/e9_text/recovery.py --models "${WIREVM_DATA:-../external-data/wirevm}/models/$RUN" \
      > "experiments/e9_text/$RUN/recovery.json"
  fi
}

case "${1:-all}" in
  data) prepare_chat ;;
  base) train_base ;;
  eval) evaluate_chat ;;
  all) prepare_chat; train_base; evaluate_chat ;;
  domain) spark/run-token.sh domain ;;
  *) echo "usage: spark/run.sh data|base|eval|all|domain" >&2; exit 2 ;;
esac
