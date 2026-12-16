#!/bin/bash
set -eu
F=experiments/e13_dialogue
D=${WIREVM_DATA:-../external-data/wirevm}/models
work=$D/e13/base
mkdir -p "$F/base" "$work/model"
cp "$D/control/vsa-scale-10/assistant.zip" "$work/model"
cp "$D/decoder-scale/decodeNL.zip" "$work/model"
python -m wirevm.distribution "$work/model" "$work/chat.zip" >"$F/base/package.json"
python browser/export.py "$work/chat.zip" "$work/browser.zip" >"$F/base/browser.json"
node "$F/panel.mjs" rvss "$work/browser.zip" "$F/base/rvss.json"
