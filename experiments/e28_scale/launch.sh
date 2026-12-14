#!/usr/bin/env bash
# One attempt, with separate status and append-only logs. Run in a persistent terminal.
set -eu
case "${1:-}" in circuits|paired|selector) ;; *) exit 2;; esac
dir=${WIREVM_DATA:-../external-data/wirevm}/e28
mkdir -p "$dir"
exec 9>"$dir/$1.lock"
flock -n 9 || exit 1
exec >>"$dir/$1.log" 2>&1
date -Is
echo running >"$dir/$1.status"
trap 'echo "$?" >"$dir/$1.status"' EXIT
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
test "$(df -Pk "$dir" | awk 'END {print $4}')" -gt 8388608
timeout --kill-after=60 9h python -u "experiments/e28_scale/$1.py"
date -Is
