source experiments/ask_or_wait/env.sh
export JOINT=experiments/joint_transition JDATA="$B/joint-transition"
export PYTHONPATH="$JOINT:$PYTHONPATH"
mkdir -p "$JDATA"
