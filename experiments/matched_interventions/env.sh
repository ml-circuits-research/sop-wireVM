source experiments/observed_history/env.sh
export EM=experiments/matched_interventions MDATA="$B/matched-interventions"
export PYTHONPATH="$EM:$PYTHONPATH"
mkdir -p "$MDATA"
