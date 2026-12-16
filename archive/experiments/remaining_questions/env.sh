source experiments/matched_interventions/env.sh
export GO=experiments/remaining_questions GDATA="$B/remaining-questions"
export PYTHONPATH="$GO:$PYTHONPATH"
mkdir -p "$GDATA"
