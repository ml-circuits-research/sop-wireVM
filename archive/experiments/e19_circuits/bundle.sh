#!/bin/bash
set -euo pipefail
L=experiments/e19_circuits
python "$L/denoise.py" train 8192 bundle
for n in 1 4;do python "$L/denoise.py" apply bundle "$n" direct practice-12;done
