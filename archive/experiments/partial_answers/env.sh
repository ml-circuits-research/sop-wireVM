source experiments/earned_replies/env.sh
export J=experiments/partial_answers PDATA="$B/partial-answers"
mkdir -p "$PDATA"
export PYTHONPATH="$J:$PYTHONPATH"
