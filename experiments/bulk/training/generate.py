"""Offer independent drawing plans to the JS executor and verify every accepted turn."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import random
import re
import subprocess
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = "bulk-generated-v1"
SPLITS = ("train", "dev", "test")
PALETTE = ROOT / "worlds/editor/palette.csv"
CONTRACT = ROOT / "schemas/tools/extensions/bulk/ops.sop"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream, strict=True)


def unique(values, kind):
    seen = set()
    for value in values:
        folded = value.strip().casefold()
        if not folded or folded in seen:
            raise ValueError(f"Empty or repeated {kind} {value!r}")
        seen.add(folded)


def offers(seed, train_per_form, eval_per_form):
    forms = list(read(HERE / "forms.csv"))
    names = list(read(HERE / "labels.csv"))
    unique((v["label"] for v in names), "label")
    unique((f["form"] for f in forms), "template id")
    unique((f[k] for f in forms for k in ("first", "next") if f[k]), "surface template")
    if {x["split"] for x in forms + names} != set(SPLITS):
        raise ValueError("Invalid split")
    patterns = {x["slot"]: x["format"] for x in read(HERE / "lists.csv")}
    palette = [x["reference"].split(".")[-1] for x in read(PALETTE) if x["base"] == "1"]
    for form in forms:
        family, split, identifier = (form[k] for k in ("family", "split", "form"))
        for i in range(train_per_form if split == "train" else eval_per_form):
            key = f"{SOURCE}|{seed}|{identifier}|{i}"
            session = digest(key.encode())
            rng = random.Random(session)
            pool = [v["label"] for v in names if v["split"] == split]
            rng.shuffle(pool)
            n = rng.choice((5, 7, 9, 13, 16))
            if len(pool) < n + 6:
                raise ValueError("Insufficient distinct labels")
            indices = rng.sample(range(n), 3)
            a, b, c = (pool[j] for j in indices)
            fresh, group = pool[n:n + 5], pool[n + 5]
            old, other, color = rng.sample(palette, 3)
            distance = rng.randint(7, 55)
            x, y = (v * rng.choice((-1, 1)) for v in rng.sample(range(9, 46), 2))
            w, h = rng.sample(range(9, 46), 2)
            p, q, k = rng.sample(range(3, 85), 3)
            params = dict(a=a, b=b, c=c, old=old, color=color, g=group, distance=distance,
                          x=x, y=y, w=w, h=h, p=p, q=q, k=k)
            params.update({f"f{index}": v for index, v in enumerate(fresh)})
            params.update({name: fmt.format(**params) for name, fmt in patterns.items()})
            texts = [form[col].format(**params) for col in ("first", "next") if form[col]]
            sample = dict(family=family, names=pool[:n], indices=indices, fresh=fresh,
                          colors=[old, other, color], sizes=[distance, x, y, w, h, p, q, k],
                          pattern=i, group=group, texts=texts)
            yield dict(source=SOURCE, session=session, split=split, family=family,
                       template=identifier, replicate=str(i)), sample


def worker():
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", MKL_NUM_THREADS="1",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", SOP_NLU_RVSS_DEVICE="cpu")
    return subprocess.Popen(["node", HERE / "worker.mjs"], cwd=ROOT, env=env,
                            text=True, encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def ask(proc, **payload):
    if payload:
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError(f"JS verifier terminated with {proc.wait()}")
    return json.loads(line)


def csv_bytes(rows):
    buff = io.StringIO(newline="")
    writer = csv.DictWriter(buff, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buff.getvalue()
    if "\r" in data or data.count("\n") != len(rows) + 1:
        raise ValueError("A row has embedded line breaks")
    return data.encode("utf-8")


def read_archive(folder, manifest):
    for row in read(folder / "manifest.csv"):
        path = folder / row["path"]
        if not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError("Invalid shard path")
        data = gzip.decompress(path.read_bytes())
        if (digest(data) != row["sha256"] or len(data.splitlines()) != int(row["rows"]) + 1
                or not 1 <= int(row["rows"]) <= 999):
            raise ValueError(f"Corrupt shard {path}")
        if any(row[k] != manifest["runtime"][k] for k in ("menu", "schema")):
            raise ValueError(f"Different menu or schema at {path}")
        for example in csv.DictReader(io.StringIO(data.decode("utf-8")), strict=True):
            folder_kind = "data" if "example" in example else "diagnostics"
            if row["split"] != example["split"] or row["kind"] != folder_kind:
                raise ValueError(f"Misfiled row in {path}")
            yield example


def write_shards(folder, shards, stamps):
    manifest = []
    for (part, split), groups in sorted(shards.items()):
        path = folder / part / split
        path.mkdir(parents=True)
        pending = []

        def flush():
            file = path / f"{len(manifest):05}.csv.gz"
            data = csv_bytes(pending)
            file.write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
            manifest.append(dict(path=file.relative_to(folder).as_posix(), split=split, kind=part,
                                 rows=len(pending), sha256=digest(data),
                                 menu=stamps["menu"], schema=stamps["schema"]))
            pending.clear()

        for group in groups:
            if len(pending) + len(group) >= 1000:
                flush()
            pending.extend(group)
        if pending:
            flush()
    data = csv_bytes(manifest)
    (folder / "manifest.csv").write_bytes(data)
    return digest(data)


def generate(args):
    out = args.output
    setup = {k: getattr(args, k) for k in ("seed", "train_per_form", "eval_per_form")}
    if min(setup["train_per_form"], setup["eval_per_form"]) < 1:
        raise ValueError("Samples per form must be positive")
    source_files = [Path(__file__).resolve(), PALETTE, CONTRACT, *sorted(HERE.glob("*.csv")),
                    *sorted(HERE.glob("*.mjs"))]
    sources = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in source_files}
    saved = defaultdict(list)
    if args.verify:
        edition = json.loads((out / "edition.json").read_text())
        setup = edition["setup"]
        if sources != edition["sources"] or digest((out / "manifest.csv").read_bytes()) != edition["manifest_sha256"]:
            raise ValueError("Generator provenance or manifest mismatch")
        for row in read_archive(out, edition):
            saved[row["session"]].append(row)
    elif out.exists():
        raise FileExistsError(f"Choose a new output path or run {out} --verify")
    shards = defaultdict(list)
    stats = {k: Counter(sessions_refused=0) for k in SPLITS}
    families = {k: Counter() for k in SPLITS}
    faults = Counter()
    texts = {k: set() for k in SPLITS}
    shapes = {k: set() for k in SPLITS}
    calls = {k: Counter() for k in SPLITS}
    all_ops = set(re.findall(r"^@(tool[.][^ ]+) core[.]type ", CONTRACT.read_text(), re.M))
    with worker() as proc:
        try:
            stamps = ask(proc)
            if args.verify and stamps != edition["runtime"]:
                raise ValueError("Runtime stamp mismatch")
            for meta, sample in offers(**setup):
                split = meta["split"]
                s = stats[split]
                s["sessions_offered"] += 1
                s["turns_offered"] += len(sample["texts"])
                bundle = saved.pop(meta["session"]) if args.verify else None
                # Replay admitted rows from frozen syntax. Re-read diagnostic
                # cases to ensure each refusal still occurs at the same step.
                if bundle and "example" in bundle[0]:
                    result = ask(proc, sample=sample, saved=bundle)
                else:
                    result = ask(proc, sample=sample)
                if "fault" in result:
                    f = result["fault"]
                    f["turn"] = str(f["turn"])
                    part = "diagnostics"
                    group = [{**meta, **f}]
                    faults[f["phase"]] += 1
                    s["sessions_refused"] += 1
                else:
                    part = "data"
                    group = [{**meta, "example": "target", **row} for row in result["rows"]]
                    s["sessions_accepted"] += 1
                    s["two_turn_sessions"] += int(len(group) == 2)
                    families[split][meta["family"]] += 1
                    for row in group:
                        s["targets"] += 1
                        utterance = row["text"].casefold()
                        texts[split].add(utterance)
                        pattern = tuple(re.findall(r"@t\d+ (tool[.][^ ]+)", row["calls"]))
                        if not pattern:
                            raise ValueError("No supervised call")
                        shapes[split].add(pattern)
                        calls[split].update(pattern)
                        s["max_positions"] = max(s["max_positions"], int(row["positions"]))
                        s["max_calls"] = max(s["max_calls"], len(pattern))
                if args.verify and group != bundle:
                    raise ValueError("Replay drift in session " + meta["session"])
                if not args.verify:
                    shards[part, split].append(group)
        finally:
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("Worker failed")
    if saved:
        raise ValueError("Unexpected sessions in archive")
    for k in SPLITS:
        if not stats[k]["targets"]:
            raise ValueError(f"No accepted targets for {k}")
        if any(texts[k] & texts[j] for j in SPLITS if j != k):
            raise ValueError("Duplicate public request across splits")
        stats[k].update(distinct_requests=len(texts[k]), distinct_call_sequences=len(shapes[k]),
                        families=len(families[k]), bulk_operations=len(all_ops.intersection(calls[k])))
    observations = dict(stats=stats, accepted_by_family=families, failures=faults, operations=calls)
    if args.verify:
        if observations != edition["observations"]:
            raise ValueError("Mismatched report and archive")
    else:
        out.mkdir(parents=True)
        manifest = write_shards(out, shards, stamps)
        edition = dict(source=SOURCE, setup=setup, sources=sources,
                       runtime=stamps, observations=observations, manifest_sha256=manifest)
        (out / "edition.json").write_text(json.dumps(edition, indent=2, sort_keys=True) + "\n")
    print(json.dumps(dict(verified=args.verify, stats=stats, faults=faults,
                          manifest=edition["manifest_sha256"]), indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int, default=731)
    cli.add_argument("--train-per-form", type=int, default=8)
    cli.add_argument("--eval-per-form", type=int, default=3)
    cli.add_argument("--verify", action="store_true", help="verify a frozen archive without modifying it")
    generate(cli.parse_args())
