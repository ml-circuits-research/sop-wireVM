"""Inventory the actual 66-operation development catalogue. Does not open test data."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from hashlib import sha256
import re

from evaluate import tests

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent

def catalogue():
    choices = Counter()
    for row in (ROOT / "worlds/editor/replies.sop").read_text().splitlines():
        choices[re.search(r'group="([^"]+)"', row)[1]] += 1
    dev = [r for p, batch in tests("typed", "dev") for g in batch for r in g if r.get("example") != "context"]
    records = [r for r in dev if "tool.dialog-reply " in r["calls"]]
    assert len(dev) == 20604 and len(records) == 2100
    by_text = defaultdict(Counter)
    sources = Counter()
    for r in records:
        assert r["turn"] == "0"
        group = re.fullmatch(r"@\S+ tool.dialog-reply source=\$user choice=\$speech\.(\S+)", r["calls"])[1]
        assert group in choices
        by_text[r["text"]][group] += 1
        sources[r["source"]] += 1
    result = {
        "dev": len(dev), "catalogue": len(records), "catalogue_sources": dict(sources),
        "distinct_messages": len(by_text), "multiple_labels": sum(len(cs)>1 for cs in by_text.values()),
        "available_groups": len(choices), "groups_with_variants": sum(v>1 for v in choices.values()),
        "available_phrases": sum(choices.values()), "turn_zero": len(records),
        "used_groups": len({k for labels in by_text.values() for k in labels}),
    }
    result["conflicting_rows"] = sum(sum(labels.values()) for labels in by_text.values() if len(labels)>1)
    result["conflicts"] = {sha256(t.encode()).hexdigest()[:16]: dict(v)
                           for t,v in by_text.items() if len(v)>1}
    (HERE / "catalogue.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)

if __name__ == "__main__":
    catalogue()
