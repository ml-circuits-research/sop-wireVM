#!/bin/bash
set -euo pipefail
L=experiments/e19_circuits
python "$L/verify.py" 8192
python "$L/train.py" direct
python "$L/evaluate.py" direct base-1-10 base-1-22 base-1-39 mixed focused
