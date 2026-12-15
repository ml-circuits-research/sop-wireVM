source experiments/episode_boundary/env.sh
export ROLES=experiments/contract_grounding RDATA="$B/contract-grounding"
export PYTHONPATH="$ROLES:$PYTHONPATH"
mkdir -p "$RDATA"
