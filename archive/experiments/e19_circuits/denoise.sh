#!/bin/bash
set -euo pipefail
L=experiments/e19_circuits
python "$L/denoise.py" train 8192
python "$L/denoise.py" direct focused practice-04 practice-12
