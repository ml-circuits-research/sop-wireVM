#!/usr/bin/env bash
# Standalone scoring reference, never imported by the VSA pipeline.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
out="$D/e33/gpt2"
mkdir -p "$out"
url=https://huggingface.co/openai-community/gpt2/resolve/607a30d783dfa663caf39e06633721c8d4cfcd7e
for file in config.json tokenizer.json model.safetensors; do
    if [[ ! -e "$out/$file" ]]; then
        curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 600 "$url/$file" -o "$out/$file.part"
        mv -n "$out/$file.part" "$out/$file"
    fi
    sha256sum "$out/$file"
done
