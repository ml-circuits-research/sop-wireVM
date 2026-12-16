source experiments/next_disclosure/env.sh
export GATE=experiments/question_value GATEDATA="$B/question-value"
export PYTHONPATH="$GATE:$PYTHONPATH"
mkdir -p "$GATEDATA"
