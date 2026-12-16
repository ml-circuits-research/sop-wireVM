#!/bin/bash
set -euo pipefail
J=experiments/e17_review
export TOKENIZERS_PARALLELISM=false
for wave in 22 39; do
    if [[ $wave == 39 ]]; then
        until grep -q '"scale-soda-0144"' "$J/bpe-data.json"; do sleep 10; done
    fi
    python "$J/bpe.py" "$wave"
done
python "$J/bpe_adapt.py" 39
python "$J/bpe_chat.py" 39
