#!/usr/bin/env bash
# A dry run unless the caller explicitly asks to submit. All scheduling is pworker's.
set -euo pipefail
cd "$(dirname "$0")/../.."
action=${1:-plan}
stage=${2:-audit}
case "$action" in plan|submit) ;; *) echo 'usage: queue.sh [plan|submit] [audit|parity|control|separate|linked|twice-parity|twice]' >&2; exit 2;; esac
case "$stage" in audit|parity|control|separate|linked|twice-parity|twice) ;; *) echo 'Unknown small-model stage.' >&2; exit 2;; esac
export PWORKER_HOME="${PWORKER_HOME:-$(realpath ../.pworker-home)}"
cli="${PWORKER_CLI:-../external/Ploinky-Worker/bin/pworker.mjs}"
venv="${VIRTUAL_ENV:-$HOME/nlp-venv}"
test -x "$venv/bin/python"
test -s "$PWORKER_HOME/config.json"
exec node "$cli" gpu-job "$action" --kinds "$PWD/workflows/jobs" --kind wirevm-references \
    --name "wirevm-references-$stage" --param "root=$PWD" --param "venv=$venv" --param "stage=$stage"
