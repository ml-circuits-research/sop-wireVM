source experiments/service_dialogues/env.sh
export D=experiments/verified_actions WORK="$B/verified-actions"
mkdir -p "$WORK"
export PYTHONPATH="$D:$PYTHONPATH"
