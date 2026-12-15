#!/bin/bash
# Run in the code repository with the reader installed and the sibling dataset checkout.
set -euo pipefail
export D=experiments/e80_context_graph E80=${E80:-../external-data/wirevm/e80}
export PYTHONPATH=".:$D:experiments/e73_grounding:experiments/e72_support:experiments/e70_semantics:experiments/e54_expect"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export WIREVM_CACHE="$E80/cache" SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
mkdir -p "$E80"
if [[ ${1:-} == --fit ]]; then
  python "$D/memory_data.py" tokens train validation
  python "$D/data_coqa.py" rvss train validation
  python "$D/memory_data.py" graph train validation
  for name in current history structure; do python "$D/fit_memory.py" "$name"; done
fi
python "$D/evaluate_map.py" current history structure no_history no_structure
python "$D/evaluate_map.py" score
python "$D/intervention.py"
python "$D/transfer.py"
if [[ -z ${DOCUMENT_PARENT:-} ]]; then
  export DOCUMENT_PARENT="$E80/parent.zip"
  python -c 'import os, pathlib, train_ground; pathlib.Path(os.environ["DOCUMENT_PARENT"]).write_bytes(train_ground.restore())'
fi
python "$D/delivery.py"
