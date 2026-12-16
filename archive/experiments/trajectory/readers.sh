source experiments/trajectory/env.sh
export SOP_NLU_SYNTAX_PYTHON=${SOP_NLU_SYNTAX_PYTHON:-$HOME/spacy-venv/bin/python}
export SOP_NLU_SYNTAX_MODEL=en_core_web_lg
export BASE=$B
mkdir -p "$BASE"/{direct,direct-cache,sample}
