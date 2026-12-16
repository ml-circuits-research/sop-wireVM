source experiments/question_sources/env.sh
export Z=experiments/question_budget ZDATA="$B/question-budget"
mkdir -p "$ZDATA"
export PYTHONPATH="$Z:$PYTHONPATH"
