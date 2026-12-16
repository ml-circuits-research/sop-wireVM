source experiments/local_frames/env.sh
export FORMS=experiments/shared_names NDATA="$B/shared-names"
export CO=experiments/combined_evidence CDATA="$B/combined-evidence"
export PYTHONPATH="$CO:$FORMS:$PYTHONPATH"
mkdir -p "$CDATA"
