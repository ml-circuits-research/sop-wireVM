# Source from the root of sop-wireVM.
export P=experiments/effects A=${A:-../external-data/wirevm/effects}
export E82=${E82:-../external-data/wirevm/e82}
export E66_WORK=${E66_WORK:-../external-data/wirevm/e66}
export EFFECT_PARENT=${EFFECT_PARENT:-$E66_WORK/toolVSS-e66-e63.zip}
export WIREVM_CACHE=${EFFECT_CACHE:-$A/cache} WIREVM_READER=rvss
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export SOPWORLD_ROOT=${SOPWORLD_ROOT:-../soplang-words-lib}
export PYTHONPATH=".:$P:experiments/e82_destinations:experiments/transport:experiments/discourse"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
mkdir -p "$WIREVM_CACHE" "$A"
