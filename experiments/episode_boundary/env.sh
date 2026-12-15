source experiments/grounded_entry/env.sh
export SHIFT=experiments/episode_boundary SHIFTDATA="$B/episode-boundary"
export PYTHONPATH="$SHIFT:$PYTHONPATH"
mkdir -p "$SHIFTDATA"
