source experiments/paired_histories/env.sh
export MASKED=experiments/incomplete_memory MASKDATA="$B/incomplete-memory"
export PYTHONPATH="$MASKED:$PYTHONPATH"
mkdir -p "$MASKDATA"
