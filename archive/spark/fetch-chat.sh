#!/usr/bin/env bash
# Pinned source files. Pass "inventory" to also fetch the rest of the assistant conversations.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
mkdir -p "$D"
fetch() {
    local dest="$D/${2##*/}"
    if [[ ! -s "$dest" ]]; then
        curl -fsSL --retry 3 "https://huggingface.co/datasets/$1/$2" -o "$dest.part"
        mv "$dest.part" "$dest"
    fi
}
fetch allenai/soda/resolve/fdc848ab0183208ea7808206c91c724414d0a071 train.parquet
smol=HuggingFaceTB/smol-smoltalk/resolve/f73fe857d519ff6ac5af2ea67c4d3834da7b8bcc
fetch "$smol" data/train-00000-of-00004.parquet
fetch roneneldan/TinyStories/resolve/f54c09fd23315a6f9c86f9dc80f725de7d8f9c64 data/train-00000-of-00004-2d5a1467fff1081b.parquet
if [[ ${1:-} == inventory ]]; then
    for n in 1 2 3; do fetch "$smol" "data/train-0000$n-of-00004.parquet"; done
fi
python3 spark/prepare-corpus.py soda "$D/train.parquet" --out "$D/soda.jsonl" --limit 20000
python3 spark/prepare-corpus.py messages "$D/train-00000-of-00004.parquet" --out "$D/smoltalk.jsonl" --limit 20000
python3 spark/prepare-corpus.py text "$D/train-00000-of-00004-2d5a1467fff1081b.parquet" --out "$D/tinystories.jsonl" --limit 20000
