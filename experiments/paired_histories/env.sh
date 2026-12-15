source experiments/revisable_state/env.sh
export PAIRED=experiments/paired_histories PAIRDATA="$B/paired-histories"
export PYTHONPATH="$PAIRED:$PYTHONPATH"
mkdir -p "$PAIRDATA"
