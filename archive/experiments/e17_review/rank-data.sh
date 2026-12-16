#!/bin/bash
set -euo pipefail
jobs=()
for i in 0 1 2 3;do python experiments/e17_review/rank_data.py "$i" & jobs+=($!);done
for pid in "${jobs[@]}";do wait "$pid";done
