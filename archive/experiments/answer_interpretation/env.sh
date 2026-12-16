source experiments/value_origin/env.sh
export VT=experiments/answer_interpretation VTEMP="$B/answer-interpretation"
export PYTHONPATH="$VT:experiments/answer_frame:$PYTHONPATH"
mkdir -p "$VTEMP"
