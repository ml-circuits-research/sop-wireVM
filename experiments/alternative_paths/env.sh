source experiments/operation_changes/env.sh
export L=experiments/alternative_paths U="$B/alternative-paths"
mkdir -p "$U"
export PYTHONPATH="$L:$PYTHONPATH"
