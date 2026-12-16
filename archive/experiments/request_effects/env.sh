# From the code repository root.
source experiments/effects/env.sh
export MP=experiments/request_effects PD="$A/request-effects"
export PYTHONPATH="$MP:$PYTHONPATH"
mkdir -p "$PD"
