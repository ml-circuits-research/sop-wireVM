source experiments/first_operation/env.sh
export NEXT=experiments/next_disclosure NEXTDATA="$B/next-disclosure"
export PYTHONPATH="$NEXT:$PYTHONPATH"
mkdir -p "$NEXTDATA"
