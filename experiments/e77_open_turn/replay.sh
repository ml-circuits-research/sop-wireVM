#!/bin/bash
# Run in the repository root with the pinned sibling dataset checkout.
set -euo pipefail
export D=experiments/e77_open_turn E77=${E77:-../external-data/wirevm/e77}
export PYTHONPATH=".:$D:experiments/e76_open_move:experiments/e73_grounding:experiments/e72_support:experiments/e70_semantics:experiments/e54_expect"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python "$D/fit_issues.py" "$@"
python "$D/measure_issues.py"
python "$D/audit_issues.py"
python "$D/trace_table.py"
