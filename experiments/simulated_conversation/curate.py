"""Verify simulation traces and stream clean, committed recipes to encode.mjs typed."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import io
from itertools import groupby
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from archive import original

HERE = Path(__file__).resolve().parent
sys.path.extend(map(str, (HERE.parent / "compare", HERE.parent / "editor", HERE.parents[1])))
from recipes import reserved as held_concepts
from traces import reserved as held_text

EXECUTOR_FORMAT = "simulated-executor-training-v1"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def executor_source(info):
    """The only editions whose admission criterion is execution alone."""
    require(info.get("design") in ("soda", "open") and info.get("purpose") == "training"
            and info.get("criterion") == "any-commit" and "partition" not in info
            and info.get("seed") and info["seed"] != "pilot",
            "Executor-only admission requires a soda/open training edition with any-commit")
    return {k: info[k] for k in ("seed", "design", "purpose", "criterion")}


def bind_executor_source(batch, source):
    if source["design"] == "soda":
        from soda_source import TRAIN
        allowed = {f"scale-soda-{index:04d}" for index in TRAIN}
        require(batch["objectives"] and all(r["record"] in allowed for r in batch["objectives"]),
                "Expected a training SODA source")
    batch["edition"].update(source)


def digest(raw):
    return sha256(raw).hexdigest()


def line(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def compressed(path):
    raw = path.read_bytes()
    return gzip.decompress(raw) if path.suffix == ".gz" else raw


def read_csv(data):
    reader = csv.DictReader(io.StringIO(data.decode(), newline=""))
    require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), "Invalid header")
    for row in reader:
        require(None not in row and None not in row.values(), "Malformed CSV record")
        yield row


def verdicts(paths, judges, audit):
    require(len(set(judges)) == len(judges), "Duplicate judge")
    require((not judges and not paths) if audit else (judges and paths),
            "Provide verdict files and required judges, or use --audit-only without either")
    votes, sources = defaultdict(dict), []
    for path in paths:
        data = compressed(path)
        sources.append({"name": path.name, "sha256": digest(data)})
        for row in read_csv(data):
            judge, verdict, reason = (row[k].strip() for k in ("judge", "verdict", "reason"))
            key = row["session"], int(row["turn"])
            require(judge and reason and key[1] >= 0, f"Missing judge or reason for {key}")
            require(verdict in ("accept", "context", "error-context", "reject"), f"Unknown verdict for {key}")
            require(judge not in votes[key], f"Repeated vote by {judge} for {key}")
            votes[key][judge] = dict(verdict=verdict, reason=reason)
    return votes, sources


class Edition:
    def __init__(self, root):
        self.root = root
        raw = (root / "edition.json").read_bytes()
        self.info = json.loads(raw)
        require(self.info["format"] == "simulated-conversation-v1" and self.info["history"] is False,
                f"Unsupported pilot {root}")
        manifest = (root / "manifest.csv").read_bytes()
        self.stamp = dict(source=root.name, edition=digest(raw), manifest=digest(manifest),
                          stamps=self.info["stamps"])
        self.parts = defaultdict(list)
        for part in read_csv(manifest):
            name = part["part"].split("/")[0]
            require(part["part"] == f"{name}/{len(self.parts[name]):04d}.csv.gz",
                    "Unordered or invalid part")
            require(all(self.info["stamps"][k] == part[k] for k in ("schema", "menu")), "Wrong schema or menu")
            self.parts[name].append(part)
        expected = set("catalog prompts objectives sessions turns steps contexts".split())
        require(set(self.parts) <= expected, "Unknown pilot table")
        catalogue = list(self.rows("catalog"))
        require(all(int(r["position"]) == i for i, r in enumerate(catalogue)), "Wrong catalogue order")
        require(digest("\n".join(r["sop"] for r in catalogue).encode()) == self.info["stamps"]["catalog"],
                "Catalogue content changed")
        prompts = list(self.rows("prompts"))
        require(sorted(r["role"] for r in prompts) == ["assistant", "human"], "Missing prompts")
        for r in prompts:
            require(digest(r["text"].encode()) == r["sha256"] == self.info["promptDigest"][r["role"]],
                    "Prompt content changed")

    def rows(self, table):
        if table=="contexts" and "snapshots" in self.info:
            from snapshots import FORMAT, contexts
            require(self.info["snapshots"]==FORMAT, "Unknown snapshot encoding")
            yield from contexts(self.stored("turns"),self.stored("steps"),self.stored(table))
        else:
            yield from self.stored(table)

    def stored(self, table):
        for part in self.parts[table]:
            data = compressed(self.root / part["part"])
            n = int(part["rows"])
            require(digest(data) == part["sha256"] and 0 < n <= 999 and
                    data.count(b"\n") == n+1 and b"\r" not in data, f"Invalid part {part['part']}")
            rows = list(read_csv(data))
            require(len(rows) == n, "Record count mismatch")
            for row in rows:
                yield {k: original(v) for k, v in row.items()}

    def sessions(self):
        ordered = {table: groupby(self.rows(table), key=lambda r: r["session"])
                   for table in ("objectives", "turns", "steps", "contexts")}
        counts = Counter()
        for meta in self.rows("sessions"):
            sid = meta["session"]
            require(meta["history"] == "false" and all(meta[r] == self.info[r]["model"] for r in ("human", "assistant")),
                    "Session actors differ from edition")
            missing = json.loads(meta.get("missing","[]"))
            require(isinstance(missing, list) and bool(missing) == (self.info.get("partition") == "unfinished"),
                    "Session outcome differs from edition purpose")
            if missing:
                require(self.info["purpose"] == "training" and self.info["design"] in ("observed","board")
                        and self.info["seed"] != "pilot" and meta["termination"] in ("turn-limit","human-ended"),
                        "Unfinished objectives must be separate from evaluation and calibration")
            blocks = {}
            for table, it in ordered.items():
                key, rows = next(it, (None, ()))
                require(key == sid, f"Session mismatch in {table} for {sid}")
                blocks[table] = list(rows)
            turns = [{"row": r, "attempts": []} for r in blocks["turns"]]
            require(len(turns) == int(meta["turns"]) and
                    all(int(t["row"]["turn"]) == i for i, t in enumerate(turns)), f"Turn order for {sid}")
            for step, context in zip(blocks["steps"], blocks["contexts"], strict=True):
                k = int(step["turn"])
                require(0 <= k < len(turns) and int(step["step"]) == len(turns[k]["attempts"]) and
                        all(step[f] == context[f] for f in ("session", "turn", "step")), f"Unpaired step in {sid}")
                turns[k]["attempts"].append({**step, **context})
            counts.update(sessions=1, turns=len(turns), decisions=len(blocks["steps"]))
            yield meta, dict(turns=turns, objectives=blocks["objectives"], missing=missing,
                             edition={k: self.info[k] for k in ("protocol", "promptDigest", "stamps", "stopOnRepeatedRefusal") if k in self.info})
        require(all(next(it, None) is None for it in ordered.values()), "Orphaned traces")
        require(all(counts[k] == self.info["retained"][k] for k in ("sessions", "turns", "decisions")),
                "Edition totals differ from traces")


def replay(child, batch):
    child.stdin.write(line(batch))
    child.stdin.flush()
    result = child.stdout.readline()
    if not result:
        raise RuntimeError(f"Executor failed for {batch['turns'][0]['row']['session']}")
    return json.loads(result)


def select(meta, batch, checked, source, votes, judges, audit):
    sid = meta["session"]
    held = any(held_concepts({"calls": t["row"]["program"]}) or held_text(t["row"]["text"])
               for t in batch["turns"])
    blocked = False
    after_error = False
    for i, (turn, check) in enumerate(zip(batch["turns"], checked, strict=True)):
        r = turn["row"]
        reviews = votes.pop((sid, i), {})
        require(not set(reviews).intersection((meta["assistant"], meta["human"])),
                f"An actor cannot independently review its own session {sid}")
        missing = sorted(set(judges) - reviews.keys())
        decisions = check.get("decisions", [])
        attempts = turn["attempts"]
        status = dict(source=source, family=meta["family"], session=sid, turn=i, judges=reviews,
                      committed_turn=check.get("turn"), repaired=r["repaired"] == "true",
                      attempted=len(attempts), decisions=len(decisions),
                      rejected_steps=[j for j, a in enumerate(attempts) if a["status"] == "rejected"],
                      rolled_back_steps=[j for j, a in enumerate(attempts) if a["status"] == "rolled-back"])
        if missing:
            status["missing_judges"] = missing
        if "skip" in check:
            # Rollback and parser failures never advance the durable clock.
            # Earlier or later independently approved requests still qualify.
            reason = check["skip"]
        elif audit:
            reason = "unscored"
        elif held:
            reason = "held-session"
        elif blocked:
            reason = "depends-on-unsafe-commit"
        elif missing or any(v["verdict"] == "reject" for v in reviews.values()):
            reason = "missing-review" if missing else "rejected-commit"
            blocked = True
        else:
            reason = check["reason"]
            if reason:
                status["structural_problem"] = reason
            if any(v["verdict"] == "context" for v in reviews.values()):
                reason = "context-review"
            # A local error may be reproduced but can never be a label.
            # Every later decision requires explicit review on that actual world.
            if any(v["verdict"] == "error-context" for v in reviews.values()):
                after_error = True
                reason = "error-context"
            elif after_error:
                reason = "after-error"
                status["after_error"] = True
            row = dict(source=source, module="simulated", split="train", session=sid, turn=check["turn"],
                       text=r["text"], syntax=r["syntax"], calls=r["program"], expected=r["response"],
                       example="context" if reason else "target")
            yield dict(status=dict(status, reason=reason or "accepted"), row=row, decisions=decisions,
                       outcome=digest(line([r.get("after"),r["response"]]).encode()))
            continue
        yield dict(status=dict(status, reason=reason))


def reviewed_steps(paths, judges):
    decisions, sources = {}, []
    for path in paths:
        raw = compressed(path)
        sources.append(dict(name=path.name, sha256=digest(raw)))
        for x in read_csv(raw):
            key = x["session"], int(x["turn"])
            require(x["stop"] in ("yes","no") and key not in decisions and x["judge"] in judges and x["reason"].strip(),
                    "Invalid or repeated call review")
            decisions[key] = dict(judge=x["judge"], positions=[int(k)-1 for k in x["calls"].split()], stop=x["stop"]=="yes", reason=x["reason"],
                                  manifest=x["manifest"], program=digest(x["program"].encode()))
    return decisions, sources


def apply_steps(staged, approved, manifest):
    # Original replay remains intact for later requests. Only the label stream
    # changes. STOP must be authorized separately and explicitly.
    for entry in staged:
        status = entry["status"]
        check = approved.pop((status["session"],status["turn"]),None)
        if check is None:
            continue
        row = entry.get("row")
        require(row and row["example"]=="context" and status["reason"] in ("context-review", "after-error")
                and not status.get("structural_problem")
                and check["judge"] in status["judges"]
                and (status["judges"][check["judge"]]["verdict"]=="context"
                     or status.get("after_error")),
                "Only independently reviewed safe context may supply individual decisions")
        require(check["manifest"]==manifest and check["program"]==digest(row["calls"].encode()),
                "Call review refers to a different program")
        n = len(entry["decisions"])
        actions = check["positions"]
        require(n==status["decisions"] and actions and sorted(set(actions))==actions and 0<=actions[0]<=actions[-1]<n-1,
                "Select valid committed calls once and in order")
        mask = actions + ([n-1] if check["stop"] else [])
        status.update(reason="reviewed-steps",step_review=check)
        row.update(example="target",learn_steps=mask)
        entry["decisions"] = [entry["decisions"][i] for i in mask]


def canonicalize(spool):
    """One approved recipe per exact model input. Divergent effects stay unsupervised."""
    winners, ambiguous = {}, set()
    for group in spool:
        for entry in group:
            if entry.get("row", {}).get("example") != "target":
                continue
            key = entry["decisions"][0][0]
            row = entry["row"]
            candidate = (len(entry["decisions"]),row["calls"],row["source"],row["session"],row["turn"])
            if key in winners and winners[key][0] != entry.get("outcome"):
                ambiguous.add(key)
            if key not in winners or candidate < winners[key][1]:
                winners[key] = entry.get("outcome"),candidate
    for group in spool:
        for entry in group:
            row=entry.get("row", {})
            if row.get("example")!="target":
                continue
            key=entry["decisions"][0][0]
            if key in ambiguous or winners[key][1][2:] != (row["source"],row["session"],row["turn"]):
                row["example"]="context"
                entry["status"]["reason"]="different-effects" if key in ambiguous else "duplicate-input"


def write_groups(spool, conflicts, summary, output):
    spool.seek(0)
    totals, reasons = Counter(), Counter()
    fingerprint = sha256()
    for data in spool:
        staged = json.loads(data)
        rows = []
        for entry in staged:
            row, status = entry.get("row"), entry["status"]
            if row and row["example"] == "target":
                clashes = [i for i, (key, _) in enumerate(entry["decisions"]) if key in conflicts]
                if clashes:
                    row["example"] = "context"
                    status.update(reason="incompatible-targets", conflicting_steps=clashes)
            if row:
                rows.append(row)
            status["example"] = row["example"] if row else "skip"
            summary["turns"].append(status)
            reasons[status["reason"]] += 1
            totals[status["example"]] += 1
            totals["attempted_steps"] += status["attempted"]
            totals["rejected_steps"] += len(status["rejected_steps"])
            totals["rolled_back_steps"] += len(status["rolled_back_steps"])
            if status["example"] == "target":
                totals["target_decisions_with_stop"] += len(entry["decisions"])
                if "learn_steps" in row:
                    totals["step_reviewed_requests"] += 1
                    totals["explicitly_approved_steps"] += len(row["learn_steps"])
                totals["repaired_targets"] += int(status["repaired"])
        if any(row["example"] == "target" for row in rows):
            require(all(i == row["turn"] for i, row in enumerate(rows)), "Discontinuous session")
            raw = line([rows])
            output.write(raw)
            fingerprint.update(raw.encode())
            totals["training_sessions"] += 1
            totals["emitted_context"] += sum(r["example"] == "context" for r in rows)
        totals["replayed_sessions"] += 1
    summary.update(totals=totals, reasons=reasons, stream_sha256=fingerprint.hexdigest(),
                   incompatible_inputs=len(conflicts))


def curate(args, output):
    evaluation=getattr(args,"evaluation",False)
    executor=getattr(args,"executor_only",False)
    paths=getattr(args,"step_reviews",[])
    if executor:
        require(not (evaluation or args.audit_only or args.verdicts or args.judge or paths),
                "Executor-only admission is train-only and cannot use reviews")
    votes, reviews = verdicts(args.verdicts, args.judge, args.audit_only or executor)
    require(not paths or (not evaluation and not args.audit_only), "No call reviews in evaluation or audit")
    approved, sources=reviewed_steps(paths,args.judge)
    report = dict(format="simulated-evaluation-v1" if evaluation else "simulated-training-v1", modules=[], judges=args.judge, reviews=reviews, turns=[])
    if executor:
        report.update(format=EXECUTOR_FORMAT, training_sources={})
    if evaluation:
        require(all(v["verdict"] != "error-context" for group in votes.values() for v in group.values()),
                "Recovery reviews are training only")
    if sources:
        report["call_reviews"]=sources
    # Keep compact recipes until all modules have been checked for contradictory
    # choices at identical causal inputs. The file contains no world snapshots.
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as spool, subprocess.Popen(
            ["node", str(HERE / "curate.mjs")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8") as child:
        choices, conflicts, seen, groups = {}, set(), set(), []
        for root in args.module:
            edition = Edition(root)
            if executor:
                require(root.name not in report["training_sources"], "Repeated simulation edition")
                report["training_sources"][root.name] = executor_source(edition.info)
            else:
                require(edition.info.get("design") not in ("soda", "open") and
                        "criterion" not in edition.info, "Use --executor-only for open and SODA training")
            transfer=edition.info.get("design")=="transfer"
            require(transfer == evaluation and (not transfer or edition.info.get("purpose")=="evaluation"),
                    "Use the separate evaluation path for transfer editions")
            report["modules"].append(edition.stamp)
            for meta, batch in edition.sessions():
                sid = meta["session"]
                require(sid not in seen, f"Repeated session {sid}")
                seen.add(sid)
                if executor:
                    bind_executor_source(batch, report["training_sources"][root.name])
                    if edition.info['seed'].startswith('continue-'):
                        from continuation import attach
                        attach(root.parent,batch,edition.info['seed'])
                checked = replay(child, batch)
                staged = list(select(meta, batch, checked, root.name, votes, args.judge, args.audit_only))
                if batch.get('prior') and any(x.get('row') for x in staged):
                    from continuation import context_only
                    staged=list(context_only(root.name,meta,batch))+staged
                if any((sid,i) in approved for i in range(len(staged))):
                    require(edition.info.get("purpose")=="training", "Training sources only")
                    apply_steps(staged,approved,edition.stamp["manifest"])
                if evaluation:
                    for entry in staged:
                        if entry.get("row"):
                            entry["row"]["split"]="transfer"
                groups.append(staged)
        child.stdin.close()
        require(child.wait() == 0, "Replay process failed")
        require(not votes, "Reviews do not match the selected sessions")
        require(not approved, "Call reviews do not match the selected sessions")
        canonicalize(groups)
        for staged in groups:
            for entry in staged:
                if entry.get("row", {}).get("example") != "target":
                    continue
                for key, label in entry["decisions"]:
                    if choices.setdefault(key, label) != label:
                        conflicts.add(key)
            spool.write(line(staged))
        write_groups(spool, conflicts, report, output)
    if evaluation:
        counts=report["totals"]
        counts["evaluation_sessions"]=counts.pop("training_sessions",0)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", type=Path, action="append", required=True)
    parser.add_argument("--verdicts", type=Path, action="append", default=[])
    parser.add_argument("--judge", action="append", default=[])
    parser.add_argument("--step-reviews", type=Path, action="append", default=[])
    parser.add_argument("--report", type=Path, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--audit-only", action="store_true")
    modes.add_argument("--executor-only", action="store_true",
                       help="Replay soda/open training turns without semantic judgements")
    args = parser.parse_args()
    require(not any(args.report.resolve().is_relative_to(p.resolve()) for p in args.module + args.verdicts + args.step_reviews),
            "Keep the report separate from source editions and judgements")
    report = curate(args, sys.stdout)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k in ("totals", "reasons", "stream_sha256")}),
          file=sys.stderr)


if __name__ == "__main__":
    main()
