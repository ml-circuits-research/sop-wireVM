source experiments/independent_requests/env.sh
export VE=experiments/value_origin VDATA="$B/value-origin"
export PYTHONPATH="$VE:$PYTHONPATH"
mkdir -p "$VDATA"
