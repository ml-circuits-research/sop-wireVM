#!/bin/bash
set -eu
L=experiments/e19_circuits
python "$L/turns.py" sample
for d in 8192 4096 16384 2048 32768;do python "$L/turns.py" "$d" 0;done
