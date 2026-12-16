source experiments/question_budget/env.sh
export P=experiments/service_dialogues PILOT_DATA="$B/service-dialogues"
mkdir -p "$PILOT_DATA"
export PYTHONPATH="$P:$PYTHONPATH"
