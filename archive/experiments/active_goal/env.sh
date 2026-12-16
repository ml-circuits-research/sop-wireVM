source experiments/question_value/env.sh
export LIVE=experiments/active_goal LIVEDATA="$B/active-goal"
export PYTHONPATH="$LIVE:$PYTHONPATH"
mkdir -p "$LIVEDATA"
