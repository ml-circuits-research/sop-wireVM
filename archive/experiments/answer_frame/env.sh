source experiments/independent_requests/env.sh
export AF=experiments/answer_frame ADATA="$B/answer-frame"
export PYTHONPATH="$AF:$PYTHONPATH"
mkdir -p "$ADATA"
