"""Stream only the release development groups to the JavaScript replay."""
import json
from evaluate import tests

for panel, batch in tests('typed', 'dev'):
    assert not panel
    for group in batch:
        assert all(r.get('example') != 'context' for r in group)
        print(json.dumps(group, ensure_ascii=False))
