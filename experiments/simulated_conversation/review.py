"""Read-only, two-stage review of verified pilots. No API calls or policy inputs from goals."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path

from archive import original


def read_pilot(root):
    info = json.loads((root / "edition.json").read_text())
    if "snapshots" in info:
        from curate import Edition
        edition=Edition(root)
        return {t:list(edition.rows(t)) for t in ("catalog","turns","steps","contexts")}
    stamps=info["stamps"]
    tables = defaultdict(list)
    with (root / "manifest.csv").open(newline="") as stream:
        for part in csv.DictReader(stream):
            name = Path(part["part"])
            if str(name.parent) not in ("catalog", "turns", "steps", "contexts"):
                continue
            raw = gzip.decompress((root / name).read_bytes())
            if (sha256(raw).hexdigest() != part["sha256"]
                    or any(stamps[k] != part[k] for k in ("schema", "menu"))):
                raise ValueError(f"Invalid pilot shard {root / name}")
            rows = list(csv.DictReader(io.StringIO(raw.decode(), newline="")))
            if len(rows) != int(part["rows"]):
                raise ValueError(f"Incorrect record count in {root / name}")
            tables[str(name.parent)].extend({k: original(v) for k, v in row.items()} for row in rows)
    return tables


def review(roots):
    requests, traces = {}, {}
    sessions, states = set(), set()
    status = Counter()
    catalog = None
    for root in roots:
        data = read_pilot(root)
        declarations = [row["sop"] for row in data["catalog"]]
        if catalog is not None and catalog != declarations:
            raise ValueError("Review different catalogs separately")
        catalog = declarations
        def key(row):
            return (row["session"], int(row["turn"]), int(row["step"]))
        steps = {key(row): row for row in data["steps"]}
        contexts = {key(row): row for row in data["contexts"]}
        if steps.keys() != contexts.keys() or len(steps) != len(data["steps"]) or len(contexts) != len(data["contexts"]):
            raise ValueError(f"Unpaired decisions in {root}")
        for row in data["turns"]:
            sid, turn = row["session"], int(row["turn"])
            sessions.add((root.name, sid))
            text, wires = row["text"], row["public_context"]
            rid = sha256(json.dumps([text, wires]).encode()).hexdigest()[:16]
            question = dict(text=text, public_context=wires)
            if requests.setdefault(rid, question) != question:
                raise ValueError("Request identifier collision")
            attempts, previous = [], wires
            while (sid, turn, len(attempts)) in steps:
                index = (sid, turn, len(attempts))
                step, context = steps.pop(index), contexts.pop(index)
                if previous != context["public_before"]:
                    raise ValueError(f"Unexpected change in public state at {index}")
                previous = context["public_after"]
                status[step["status"]] += 1
                states.add(context["public_before"])
                attempts.append({k: step[k] for k in ("step", "raw", "status", "error", "result", "transaction")})
            tid = f"{root.name}/{sid}/{turn}"
            if tid in traces:
                raise ValueError(f"Duplicate trace {tid}")
            traces[tid] = dict(request=rid, attempts=attempts, **{k: row[k] for k in
                               ("response", "error", "reader_error", "repaired", "before", "after")})
        if steps or contexts:
            raise ValueError(f"Unmatched decisions in {root}")
    counts = dict(sessions=len(sessions), turns=len(traces), unique_requests=len(requests),
                  unique_texts=len({r["text"] for r in requests.values()}), decisions=sum(status.values()),
                  unique_dynamic_contexts=len(states), status=status,
                  repaired_turns=sum(t["repaired"] == "true" for t in traces.values()))
    return dict(summary=counts, requests=dict(catalog=catalog, requests=dict(sorted(requests.items()))), traces=traces)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("view", choices=("summary", "requests", "traces"))
    cli.add_argument("pilots", type=Path, nargs="+")
    args = cli.parse_args()
    print(json.dumps(review(args.pilots)[args.view], ensure_ascii=False, indent=2))
