source experiments/answer_interpretation/env.sh
export EQ=experiments/supported_questions EDATA="$B/supported-questions"
export PYTHONPATH="$EQ:$PYTHONPATH"
mkdir -p "$EDATA"
