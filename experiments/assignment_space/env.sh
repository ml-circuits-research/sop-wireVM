source experiments/joint_transition/env.sh
export COMBO=experiments/assignment_space CDATA="$B/assignment-space"
mkdir -p "$COMBO" "$CDATA"
export PYTHONPATH="$COMBO:$PYTHONPATH"
