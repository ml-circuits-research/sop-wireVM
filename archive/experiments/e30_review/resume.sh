#!/usr/bin/env bash
# Run after a worker interruption. All completed sessions remain on disk.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
A=experiments/e30_review
exec 6>"$D/e30/resume.lock"
flock -n 6 || exit 1
exec >>"$D/e30/resume.log" 2>&1
trap 'echo "$?" >"$D/e30/resume.status"' EXIT
echo waiting >"$D/e30/resume.status"
date -Is
while [[ $(cat "$D/e30/review.status") == running ]]; do sleep 30; done
if [[ $(cat "$D/e30/review.status") != 0 ]]; then
    echo resuming >"$D/e30/resume.status"
    bash "$A/run.sh"
fi
if [[ $(cat "$D/e33/queue.status") == 3 ]]; then
    bash experiments/e33_bench/queue.sh
fi
date -Is
