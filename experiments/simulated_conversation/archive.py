"""Write only replay-verified sessions as one-line records and verify the round trip."""
import csv
import gzip
from hashlib import sha256
import io
import json
import os
import tempfile
from pathlib import Path
import sys

csv.field_size_limit(16 * 1024 * 1024)


def escaped(value):
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def original(value):
    return value.replace("%0D", "\r").replace("%0A", "\n").replace("%25", "%")


def string(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float, str)):
        return str(value)
    raise TypeError("SOP data and metadata use scalar columns only")


def table(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    expected = []
    for row in rows:
        record = {key: string(value) for key, value in row.items()}
        expected.append(record)
        writer.writerow({key: escaped(value) for key, value in record.items()})
    raw = stream.getvalue().encode()
    assert raw.count(b"\n") == len(rows) + 1 and b"\r" not in raw
    recovered = [{k: original(v) for k, v in row.items()}
                 for row in csv.DictReader(io.StringIO(raw.decode()))]
    assert recovered == expected
    return raw


def reread(turns):
    # One fresh batch through the standard training adapter. Never update a
    # committed reading or use a possibly stale cache left by another run.
    if not turns:
        return
    with tempfile.TemporaryDirectory() as cache:
        os.environ["WIREVM_CACHE"] = cache
        os.environ["SOP_NLU_RVSS_DEVICE"] = "cpu"
        os.environ.setdefault("SOPLANG_NLU_ROOT", "../soplang-nlu")
        from wirevm.reading import Readings
        circuits = Readings("rvss").read([t["text"] for t in turns])
        for circuit, turn in zip(circuits, turns, strict=True):
            if (circuit or "") != turn["syntax"]:
                raise ValueError("Training reader disagrees with live syntax")


def publish(out, report, data):
    out.mkdir(parents=True, exist_ok=True)
    allowed = {s["session"] for s in data["sessions"]}
    assert len(allowed) == len(data["sessions"]) == report["retained"]["sessions"]
    assert len(data["turns"]) == report["retained"]["turns"]
    catalog = "\n".join(record["sop"] for record in data["catalog"])
    assert sha256(catalog.encode()).hexdigest() == report["stamps"]["catalog"]
    assert len(data["steps"]) == len(data["contexts"]) == report["retained"]["decisions"]
    for action, context in zip(data["steps"], data["contexts"], strict=True):
        assert all(action[k] == context[k] for k in ("session", "turn", "step"))
        if action["transaction"] != "commit":
            assert context["world_before"] == context["world_after"]
        if action["error"] or action["stop"]:
            assert context["public_before"] == context["public_after"]
    reread(data["turns"])
    manifest = []
    protocol = report["protocol"]
    if protocol in ("sop-result-teacher-stop", "sop-result-teacher-memory"):
        assert report.get("design") == "open" and report.get("purpose") == "training"
        assert report.get("seed") and report["seed"] != "pilot" and report.get("criterion") == "any-commit"
    else:
        assert protocol in ("single-sop-wire", "sop-result", "sop-result-public-prefix")
    template = Path(__file__).with_name("MODULE.md").read_bytes()
    if report.get("design") == "soda":
        template = Path(__file__).with_name("SOURCE.md").read_bytes()
    if report.get("design") == "open":
        template = Path(__file__).with_name("OPEN.md").read_bytes()
    if report.get("partition") == "unfinished":
        template = Path(__file__).with_name("UNFINISHED.md").read_bytes()
    assert template.count(b"protocol=single-sop-wire") == 1
    files = {"README.md": template.replace(b"protocol=single-sop-wire", b"protocol=" + protocol.encode())}
    for block, rows in data.items():
        if block not in ("prompts", "catalog"):
            assert all(row["session"] in allowed for row in rows)
        for start in range(0, len(rows), 999):
            batch = rows[start:start + 999]
            raw = table(batch)
            name = f"{block}/{start // 999:04d}.csv.gz"
            files[name] = gzip.compress(raw, mtime=0)
            manifest.append(dict(part=name, rows=len(batch), sha256=sha256(raw).hexdigest(),
                                 schema=report["stamps"]["schema"], menu=report["stamps"]["menu"]))
    files["manifest.csv"] = table(manifest)
    files["edition.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    # No replacement, even when a run on another machine has a different gzip stream.
    for path in out.rglob("*"):
        if path.is_file() and str(path.relative_to(out)) not in files and path.name != "README.md":
            raise FileExistsError(f"Unexpected file in pilot edition: {path.name}")
    for name, payload in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = gzip.decompress if name.endswith(".gz") else bytes
        if path.exists() and raw(path.read_bytes()) != raw(payload):
            raise FileExistsError("Choose a fresh edition directory when pilot data change")
    for name, payload in files.items():
        path = out / name
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(payload)
    for row in manifest:
        raw = gzip.decompress((out / row["part"]).read_bytes())
        assert sha256(raw).hexdigest() == row["sha256"]
        assert raw.count(b"\n") == row["rows"] + 1 <= 1000
    return dict(parts=len(manifest), sha256=sha256(files["manifest.csv"]).hexdigest())


if __name__ == "__main__":
    if sys.argv[1:] == ["--rows"]:
        payload = json.loads(next(sys.stdin))
        blocks = payload["data"] = {key: [] for key in payload.pop("blocks")}
        for line in sys.stdin:
            key, row = json.loads(line)
            blocks[key].append(row)
    else:
        payload = json.load(sys.stdin)
    print(json.dumps(publish(Path(payload["out"]), payload["report"], payload["data"])))
