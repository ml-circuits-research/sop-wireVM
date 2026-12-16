#!/bin/bash
set -euo pipefail
J=experiments/e17_review
python "$J/negative.py"
workers=()
for n in 0 1 2 3;do node "$J/negative.mjs" "$n" "$((n+4))" & workers+=($!);done
for pid in "${workers[@]}";do wait "$pid";done
