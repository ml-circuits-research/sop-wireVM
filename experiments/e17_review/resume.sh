#!/bin/bash
# Resume exactly the previously saved optimizer and RNG after preprocessing all remaining modules.
set -euo pipefail
D=${WIREVM_DATA:-../external-data/wirevm}
I=experiments/e16_transfer
J=experiments/e17_review
until [ -s "$D/e17/points/scale-soda-0144.json" ] && grep -q '"scale-soda-0144"' "$I/audit.json" && grep -q '"scale-soda-0144"' "$J/points.json";do sleep 15;done
python - <<'PY'
import json
from pathlib import Path
p=Path('experiments')
audit=json.loads((p/'e16_transfer/audit.json').read_text())
cache=json.loads((p/'e17_review/points.json').read_text())
training=json.loads((p/'e16_transfer/train.json').read_text())
assert len(training['episodes'])>=22
for name in training['planned'][88:]:
    assert cache[name]['source']==audit[name]['sha256']
    assert cache[name]['stats']['items']==audit[name]['training']['items']
PY
python "$I/extend.py" "$D/models" --batch 48 --allow-batch-change --point-cache "$D/e17/points"
