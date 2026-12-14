#!/usr/bin/env bash
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
A=experiments/e30_review
mkdir -p "$D/e30"
exec 7>"$D/e30/review.lock"
flock -n 7 || exit 1
exec >>"$D/e30/review.log" 2>&1
date -Is
export LOCAL_LLM_CTX=32768 LOCAL_LLM_PARALLEL=4 LOCAL_LLM_CACHE_RAM=1024
export LOCAL_LLM_PORT=8090 REVIEW_PORT=8090
export WIREVM_READER=rvss WIREVM_CACHE="$D/e30/readings"
tool=../soplang-nlu/tools/local-llm.sh
pidfile=../local-llm/run/server.pid
echo running >"$D/e30/review.status"
owned=''
finish(){
    code=$?
    if [[ -n "$owned" && -f "$pidfile" && "$(cat "$pidfile")" == "$owned" ]]; then
        "$tool" stop
    fi
    echo "$code" >"$D/e30/review.status"
}
trap finish EXIT
for path in wire12/8/chat.zip point12/8/chat.zip circuit6/8/circuit.zip; do
    test -s "$D/models/e29/$path"
done
if "$tool" status | grep -q 'not running'; then
    "$tool" start --wait
    owned=$(cat "$pidfile")
fi
curl -sf "http://127.0.0.1:$REVIEW_PORT/health"
CUDA_VISIBLE_DEVICES='' timeout --kill-after=60 3h python -u "$A/review.py"
date -Is
