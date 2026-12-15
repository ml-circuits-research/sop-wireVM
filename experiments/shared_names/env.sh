source experiments/evidence_paths/env.sh
export FORMS=experiments/shared_names NDATA="$B/shared-names"
export PYTHONPATH="$FORMS:$PYTHONPATH"
mkdir -p "$NDATA"
