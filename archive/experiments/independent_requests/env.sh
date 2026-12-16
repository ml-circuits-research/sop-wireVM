source experiments/matched_interventions/env.sh
export SW=experiments/independent_requests SDATA="$B/independent-requests"
export PYTHONPATH="$SW:$PYTHONPATH"
mkdir -p "$SDATA"
