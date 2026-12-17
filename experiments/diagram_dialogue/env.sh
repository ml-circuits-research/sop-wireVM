export DD=experiments/diagram_dialogue DR=../external-data/wirevm/diagram-dialogue
export SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT="${SOPWORLD_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../sopworld" && pwd)}" WIREVM_CACHE="$DR/reader"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=".:$DD"
mkdir -p "$DR" "$WIREVM_CACHE"
export PYTHONPATH="$DR/deps:$PYTHONPATH"
export NX="$DR/wording"
mkdir -p "$NX"
