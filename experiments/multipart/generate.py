"""Replay coherent multipart episodes in the typed editor and its extension."""
import argparse
import csv
import gzip
import importlib.util
import io
import json
import os
import random
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT.parent / "sop-llm-dataset/dataset/assistant"
DONOR = "simulated-conversation-human-terra-actor-conversation-v1"
SOURCE = "multipart-generated-v1"
# Reuse the drawing corpus's line-bounded archives and per-module checks.
spec = importlib.util.spec_from_file_location("bulk_generator", HERE.parent / "bulk/training/generate.py")
bulk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bulk)
read, digest, splits = bulk.read, bulk.digest, bulk.SPLITS


def checked(ok, reason):
    if not ok:
        raise ValueError(reason)


def donations():
    parent = DATA / DONOR
    review = DATA / "simulated-reviews-v1" / DONOR
    ballot = json.loads((review / "review.json").read_text())
    votes = gzip.decompress((review / "verdicts.csv.gz").read_bytes())
    manifest = (parent / "manifest.csv").read_bytes()
    checked(ballot["purpose"] == "training" and ballot["manifest"] == digest(manifest)
            and ballot["source"] == DONOR and digest(votes) == ballot["sha256"], "Unverified donor")
    allowed = {r["session"] for r in csv.DictReader(io.StringIO(votes.decode()))
               if r["verdict"] == "accept" and r["turn"] == "0"}
    wanted = {r["session"]: r for r in read(HERE / "continued.csv")}
    donors = {}
    for m in csv.DictReader(io.StringIO(manifest.decode())):
        if not m["part"].startswith("turns/"):
            continue
        payload = gzip.decompress((parent / m["part"]).read_bytes())
        checked(m["sha256"] == digest(payload), "Donor shard mismatch")
        for r in csv.DictReader(io.StringIO(payload.decode())):
            sid = r["session"]
            if r["turn"] != "0" or sid not in wanted:
                continue
            checked(sid in allowed and not r["error"] and not r["reader_error"], "Unaccepted donor")
            d = wanted[sid]
            facts = [dict(field=d[f"field{i}"], value=d[f"value{i}"], subject="relative", act="write")
                     for i in (1, 2)]
            vals = {k: r[k].replace("%0A", " ").replace("%25", "%")
                    for k in ("text", "before", "after", "syntax")}
            donors[d["id"]] = dict(**vals, session=sid, kind=d["kind"], role=d["role"],
                                    calls=r["program"], facts=facts, target=d["target"])
    checked(len(donors) == len(wanted), "No approved donor for a continuation")
    return donors, dict(source=DONOR, manifest=digest(manifest), votes=digest(votes))


def scenarios(setup, donors):
    forms = list(read(HERE / "forms.csv"))
    labels = list(read(HERE / "values.csv"))
    contexts = list(read(HERE / "contexts.csv"))
    colors = [r["reference"].split(".")[-1] for r in read(bulk.PALETTE)
              if r["base"] == "1" and not r["reference"].endswith(".grey")]
    keys = ("train_a", "train_b", "train_c", "dev", "test")
    bulk.unique((r[k] for r in forms for k in keys), "multipart template")
    bulk.unique((r[k] for r in labels for k in ("person", "label", "city", "role", "job")), "vocabulary entry")
    checked({r["split"] for r in labels} == set(splits), "Unknown split")

    def build(split, template, phrase, group, family, i, donor=None):
        seed = setup["seed"]
        session = digest(f"{SOURCE}|{seed}|{template}|{i}".encode())
        rng = random.Random(session)
        pool = [r for r in labels if r["split"] == split]

        def take(field, n):
            return rng.sample([r[field] for r in pool], n)

        person, alias, peer = take("person", 3)
        city, base, former, peercity = take("city", 4)
        job, peerjob = take("job", 2)
        box, second, third, rename = take("label", 4)
        age = rng.randrange(20, 77)
        v = dict(person=person, alias=alias, peer=peer, city=city, base=base, former=former,
                 peercity=peercity, job=job, peerjob=peerjob, role=take("role", 1)[0],
                 box=box, second=second, third=third, rename=rename, age=age,
                 colour=rng.choice(colors), distance=rng.randrange(10, 64))
        history = {r["key"]: r[split].format(**v) for r in contexts}
        sample = dict(family=family, text=phrase.format(**v), context=history, v=v, donor=donor)
        meta = dict(source=SOURCE, split=split, session=session, family=family, category=group,
                    template=template, replicate=str(i))
        return meta, sample

    for r in forms:
        for key in keys:
            split = key.split("_")[0]
            n = setup["train_per_form" if split == "train" else "eval_per_form"]
            for i in range(n):
                yield build(split, r["family"] + "-" + key, r[key], r["category"], r["family"], i)
    for key, d in donors.items():
        yield build("train", "return-" + key, d["target"], "two-questions", "continued", 0, d)


def generate(args):
    out = args.output
    previous = defaultdict(list)
    cfg = {k: getattr(args, k) for k in ("seed", "train_per_form", "eval_per_form")}
    checked(cfg["train_per_form"] >= 1 and cfg["eval_per_form"] >= 1, "Empty split")
    base = HERE.parent
    sources = {f.relative_to(ROOT).as_posix(): digest(f.read_bytes()) for f in [
        Path(__file__).resolve(), *sorted(HERE.glob("*.csv")), HERE / "episodes.mjs",
        HERE / "verify.mjs", HERE / "worker.mjs", Path(bulk.__file__), bulk.PALETTE,
        base / "compare/ui/committed-replies.mjs", base / "compare/inference.mjs",
        base / "expanded/request.mjs", base / "simulated_conversation/world.mjs"]}
    donors, lineage = donations()
    if args.verify:
        edition = json.loads((out / "edition.json").read_text())
        checked(edition["sources"] == sources and edition["parent"] == lineage, "Changed provenance")
        checked(edition["manifest_sha256"] == digest((out / "manifest.csv").read_bytes()), "Manifest changed")
        cfg = edition["setup"]
        for row in bulk.read_archive(out, edition):
            previous[row["session"]].append(row)
    elif out.exists():
        raise FileExistsError(f"Choose a new output path or verify {out}")

    shards = defaultdict(list)
    texts, plans, requests = ({k: set() for k in splits} for _ in range(3))
    stats = {k: Counter(refusals=0, long_history=0) for k in splits}
    families, categories = ({k: Counter() for k in splits} for _ in range(2))
    phases = Counter()
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", SOP_NLU_RVSS_DEVICE="cpu",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    with subprocess.Popen(["node", HERE / "worker.mjs"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8", cwd=ROOT, env=env) as proc:
        try:
            stamps = bulk.ask(proc)
            if args.verify:
                checked(edition["runtime"] == stamps, "Runtime changed")
            for meta, sample in scenarios(cfg, donors):
                split = meta["split"]
                s = stats[split]
                s["offered_sessions"] += 1
                saved = previous.pop(meta["session"]) if args.verify else None
                verified = saved if saved and "example" in saved[0] else None
                data = bulk.ask(proc, sample=sample, saved=verified)
                if "fault" in data:
                    path = "diagnostics"
                    bundle = [{**meta, **data["fault"]}]
                    s["refusals"] += 1
                    phases[data["fault"]["phase"]] += 1
                else:
                    path = "data"
                    bundle = [{**meta, **row} for row in data["rows"]]
                    row = bundle[-1]
                    checked(row["example"] == "target" and int(row["turn"]) == len(bundle) - 1
                            and all(r["example"] == "context" for r in bundle[:-1]), "Bad turn order")
                    parts = int(row["parts"])
                    reads = int(row["answers"])
                    checked(parts >= 2 and reads >= 1, "Missing supervised part")
                    lags = [int(row["turn"]) - int(t) // 2 for t in row["source_turns"].split()]
                    checked(len(lags) == reads and min(lags) >= 1, "Missing historical source")
                    s["target_requests"] += 1
                    s["context_rows"] += len(bundle) - 1
                    s["reviewed_donors"] += int(bool(bundle[0]["inherited"]))
                    s["writes"] += int(row["facts"])
                    s["corrections"] += int("$act.correct" in row["calls"])
                    s["answers_from_memory"] += reads
                    s["two_reports"] += int(reads == 2)
                    s["active_facts_and_board"] += int(row["active_both"])
                    s["long_history"] += int(len(bundle) > 10 and int(row["world_wires"]) > 100)
                    s["greetings"] += int(row["greeting"])
                    s["edits"] += int(bool(row["drawing"]))
                    s["delivered_parts"] += parts
                    s["oldest_fact_across_detour"] += int(max(lags) >= 2)
                    s["max_lag"] = max(s["max_lag"], *lags)
                    s["max_steps"] = max(s["max_steps"], row["calls"].count("@t"))
                    s["max_positions"] = max(s["max_positions"], int(row["positions"]))
                    s["max_world_wires"] = max(s["max_world_wires"], int(row["world_wires"]))
                    s["max_positions_expanded"] = max(s["max_positions_expanded"], int(row["expanded_positions"]))
                    s["max_past"] = max(s["max_past"], len(bundle) - 1)
                    families[split][meta["family"]] += 1
                    categories[split][meta["category"]] += 1
                    texts[split].update(r["text"].casefold() for r in bundle)
                    requests[split].add(row["text"].casefold())
                    plans[split].add(" ".join(w for w in row["calls"].split() if w.startswith("tool.")))
                if args.verify:
                    checked(saved == bundle, f"Reproduction drift at {meta['session']}")
                else:
                    shards[path, split].append(bundle)
        finally:
            proc.stdin.close()
            checked(proc.wait() == 0, "JS verifier failed")
    checked(not previous, "Unexpected sessions")
    for k in splits:
        checked(not any(texts[k] & texts[j] for j in splits if j != k), "Request appears in different splits")
        checked(stats[k]["target_requests"] > 0, "No completed episodes")
        stats[k].update(distinct_call_sequences=len(plans[k]), distinct_all_texts=len(texts[k]),
                        distinct_target_texts=len(requests[k]))
    summary = dict(stats=stats, categories=categories, families=families, phases=phases)
    if args.verify:
        checked(edition["summary"] == summary, "Changed results")
    else:
        out.mkdir(parents=True)
        manifest = bulk.write_shards(out, shards, stamps)
        edition = dict(source=SOURCE, setup=cfg, sources=sources, runtime=stamps, parent=lineage,
                       summary=summary, manifest_sha256=manifest)
        (out / "edition.json").write_text(json.dumps(edition, indent=2, sort_keys=True) + "\n")
    print(json.dumps(dict(verified=args.verify, stats=stats, phases=phases,
                          manifest=edition["manifest_sha256"]), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=731)
    parser.add_argument("--train-per-form", type=int, default=8)
    parser.add_argument("--eval-per-form", type=int, default=3)
    parser.add_argument("--verify", action="store_true")
    generate(parser.parse_args())
