#!/bin/bash
set -euo pipefail
I=experiments/e16_transfer
model=../nlu-demo/docs/build/wire/social.zip
python - "$model" <<'PY'
import hashlib,json,sys
from pathlib import Path
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()==json.loads(Path('experiments/e12_social/browser.json').read_text())['sha256']
PY
mkdir -p "$I/social"
for entry in fresh:$I short:experiments/e13_dialogue long:experiments/e14_pairs;do
  node "$I/panel.mjs" "$model" rvss "${entry#*:}" greedy "$I/social/${entry%%:*}-greedy.json"
done
