source experiments/alternative_paths/env.sh
export EM=experiments/matched_interventions MDATA="$B/matched-interventions"
export Y=experiments/earned_replies V="$B/earned-replies"
mkdir -p "$V"
export PYTHONPATH="$Y:$PYTHONPATH:$EM"
