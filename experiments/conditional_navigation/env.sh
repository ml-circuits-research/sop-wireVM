# Source from sop-wireVM.
source experiments/effects/env.sh
export NV=experiments/conditional_navigation ND="$A/conditional-navigation"
export PYTHONPATH="$NV:experiments/navigation:$PYTHONPATH"
mkdir -p "$ND"
