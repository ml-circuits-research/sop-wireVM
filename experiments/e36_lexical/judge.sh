#!/usr/bin/env bash
set -euo pipefail
P=experiments/e36_lexical
D=${WIREVM_DATA:-../external-data/wirevm}/e36
mkdir -p "$D"
exec 7>"$D/judge.lock"
flock -n 7 || exit 1
exec >>"$D/judge.log" 2>&1
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export LOCAL_LLM_CTX=32768 LOCAL_LLM_PARALLEL=4 LOCAL_LLM_CACHE_RAM=1024
export LOCAL_LLM_PORT=8090 REVIEW_PORT=8090
tool=../soplang-nlu/tools/local-llm.sh
pidfile=../local-llm/run/server.pid
owned=''
release(){
    if [[ -n "$owned" && -f "$pidfile" && "$(cat "$pidfile")" == "$owned" ]]; then
        "$tool" stop
    fi
    owned=''
}
trap 'code=$?; release; echo "$code" >"$D/judge.status"' EXIT
echo running >"$D/judge.status"
for stage in 01 12 49; do
    while [[ ! -s "$D/pairs-$stage.json" ]]; do
        test "$(cat "$D/score.status")" = running || exit 3
        sleep 30
    done
    for retry in 1 2 3; do
        if "$tool" status | grep -q 'not running'; then
            "$tool" start --wait
            owned=$(cat "$pidfile")
        fi
        if curl -fsS 'http://127.0.0.1:8090/health' && CUDA_VISIBLE_DEVICES='' python -u "$P/blind.py" grade "$stage"; then
            break
        fi
        sleep 30
    done
    release
    test -s "$P/judgment-$stage.json"
done
date -Is
