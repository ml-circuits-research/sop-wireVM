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
for path in wire12/8/chat.zip point12/8/chat.zip circuit6/8/circuit.zip wire6/8/chat.zip point6/8/chat.zip circuit12/8/circuit.zip; do
    test -s "$D/models/e29/$path"
done
if "$tool" status | grep -q 'not running'; then
    "$tool" start --wait
    owned=$(cat "$pidfile")
fi
curl -sf "http://127.0.0.1:$REVIEW_PORT/health"
# Avoid concurrent dense 8,192-by-98,654 codebooks across three panels.
# Each completed conversation and each completed context panel is resumable.
if [[ ! -s "$D/e30/summary.json" ]]; then
    CUDA_VISIBLE_DEVICES='' timeout --kill-after=60 6h python -u "$A/review.py"
fi
if [[ ! -s "$D/e30/alternate/summary.json" ]]; then
    CUDA_VISIBLE_DEVICES='' REVIEW_GROUP=alternate timeout --kill-after=60 6h python -u "$A/review.py"
fi
CUDA_VISIBLE_DEVICES='' python -u "$A/depth.py"
CUDA_VISIBLE_DEVICES='' EVAL_JOBS=1 python -u experiments/e32_context/score.py wire12-8 point12-8 wire6-8 point6-8 circuit6-8 circuit12-8 >>"$D/e32/score.log" 2>&1
CUDA_VISIBLE_DEVICES='' python -u experiments/e32_context/judge.py
date -Is
