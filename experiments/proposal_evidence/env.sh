source experiments/answer_interpretation/env.sh
export WC=experiments/proposal_evidence WCD="$B/proposal-evidence"
export PYTHONPATH="$WC:$PYTHONPATH"
mkdir -p "$WCD"
