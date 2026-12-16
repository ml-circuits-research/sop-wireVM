# From the root of sop-wireVM.
source experiments/observed_history/env.sh
export R=experiments/earned_operations W="$B/earned-operations"
export PYTHONPATH="$R:experiments/request_on_path:$PYTHONPATH"
mkdir -p "$W"
