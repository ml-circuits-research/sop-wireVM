source experiments/contract_grounding/env.sh
export ASK=experiments/one_clarification QDATA="$B/one-clarification"
export PYTHONPATH="$ASK:$PYTHONPATH"
mkdir -p "$QDATA"
