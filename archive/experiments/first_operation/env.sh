source experiments/revisable_state/env.sh
export ENTRY=experiments/first_operation ENTRYDATA="$B/first-operation"
export PYTHONPATH="$ENTRY:$PYTHONPATH"
mkdir -p "$ENTRYDATA"
