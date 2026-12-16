#!/bin/bash
set -euo pipefail
L=experiments/e19_circuits
python "$L/train.py" distance --loss distance
python "$L/repeat.py" distance 4
python "$L/evaluate.py" distance base-1-39 mixed focused practice-02 practice-04
python "$L/isolate.py" distance focused practice-04
