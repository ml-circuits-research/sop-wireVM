source experiments/obligations/env.sh
export H=experiments/role_transfer T="$B/transfer-roles"
export V=experiments/text_witnesses F="$B/text-witnesses"
export PYTHONPATH="$V:$H:$PYTHONPATH"
mkdir -p "$F"
