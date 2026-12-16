source experiments/result_focus/env.sh
export OBS=experiments/observed_history ODATA="$B/observed-history"
export PYTHONPATH="$OBS:$PYTHONPATH"
mkdir -p "$ODATA"
