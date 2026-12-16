source experiments/joint_transition/env.sh
export TR=experiments/evidence_paths TDATA="$B/evidence-paths"
export PYTHONPATH="$TR:$PYTHONPATH"
mkdir -p "$TDATA"
