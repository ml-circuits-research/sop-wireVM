source experiments/revisable_state/env.sh
export AUDIT=experiments/argument_sources AUDITDATA="$B/argument-sources"
export PYTHONPATH="$AUDIT:$R:$J:$PYTHONPATH"
mkdir -p "$AUDITDATA"
