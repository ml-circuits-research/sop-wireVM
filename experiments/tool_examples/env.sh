source experiments/verified_actions/env.sh
export TE=experiments/tool_examples EXAMPLES="$WORK/usage"
mkdir -p "$EXAMPLES"
export PYTHONPATH="$TE:$PYTHONPATH"
