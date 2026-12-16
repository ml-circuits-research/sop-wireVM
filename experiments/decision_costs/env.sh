source experiments/operation_changes/env.sh
export T=experiments/decision_costs C="$B/decision-costs"
mkdir -p "$C"
export PYTHONPATH="$T:$PYTHONPATH"
