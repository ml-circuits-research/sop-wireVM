#!/bin/bash
set -euo pipefail
L=experiments/e19_circuits
case "$1" in
  wide) labels=(practice-04 practice-12);;
  distance) labels=(practice-12);;
  *) exit 2;;
esac
python "$L/repeat.py" "$1" 12
python "$L/evaluate.py" "$1" "${labels[@]}"
if [[ "$1" == distance ]];then
    python "$L/denoise.py" apply clean 4 distance practice-12
fi
