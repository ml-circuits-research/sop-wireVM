source experiments/evidence_paths/env.sh
export NUC=experiments/language_core KDATA="$B/language-core"
export PYTHONPATH="$NUC:$PYTHONPATH"
mkdir -p "$KDATA"
