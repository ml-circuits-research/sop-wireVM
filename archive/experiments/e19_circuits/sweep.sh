#!/bin/bash
set -eu
L=experiments/e19_circuits
python "$L/recovery.py" sample
for d in 2048 4096 8192 16384 32768;do python "$L/recovery.py" "$d" 0;done
