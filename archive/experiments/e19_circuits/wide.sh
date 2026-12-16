#!/bin/bash
set -euo pipefail
L=experiments/e19_circuits
python "$L/train.py" wide --dim 16384 --staged 10
python "$L/verify.py" 16384
python "$L/evaluate.py" wide base-1-10 base-1-22 base-1-39 mixed focused
