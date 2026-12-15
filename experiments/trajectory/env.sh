# Source in the root of sop-wireVM.
source experiments/effects/env.sh
export J=experiments/trajectory B=${B:-$A/prefix}
export PYTHONPATH="$J:$PYTHONPATH"
mkdir -p "$B"
