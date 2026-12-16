source experiments/partial_answers/env.sh
export XS=experiments/question_sources XDATA="$B/question-sources"
mkdir -p "$XDATA"
export PYTHONPATH="$XS:$PYTHONPATH"
