source experiments/combined_evidence/env.sh
export RF=experiments/result_focus FDATA="$B/result-focus"
export PYTHONPATH="$RF:$PYTHONPATH"
mkdir -p "$FDATA"
