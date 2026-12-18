"""Deterministic shuffled review on the unchanged, previously exported DEV panel."""
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ["R"])
N = 20604


def key(row):
    return tuple(str(row[k]) for k in ("source", "session", "turn"))


def digest(prefix, mode, row):
    raw = json.dumps([prefix, mode, *key(row)], separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def catalogue(row):
    g = row["gold_calls"]
    return len(g) == 1 and g[0]["type"] == "tool.dialog-reply"


def stratum(row):
    if catalogue(row):
        return "agreement" if row["ok"] else "catalogue"
    if row["domain"] in ("dialog", "draw") and not row["ok"]:
        return row["domain"]


def pick():
    selected = []
    common = {}
    for mode in ["toolVSS", "wireVSS"]:
        with (ROOT / (mode + "-own.jsonl")).open() as f:
            rows = list(map(json.loads, f))
        assert len(rows) == len({key(r) for r in rows}) == N
        assert sum(map(catalogue, rows)) == 2100
        dev = json.loads((HERE.parent / "results" / f"typed-{mode}-development.json").read_text())
        assert sum(r["ok"] for r in rows) == dev["scores"]["all"]["success"]
        texts = {key(r): (r["text"], r["gold_calls"], r["gold_response"]) for r in rows}
        if common:
            assert common == texts
        common = texts
        by_session = defaultdict(list)
        pools = defaultdict(list)
        for row in rows:
            by_session[key(row)[:2]].append(row)
            pools[stratum(row)].append(row)
        for group in ["catalogue", "dialog", "draw", "agreement"]:
            size = 10 if group == "agreement" else 20
            ordered = sorted(pools[group], key=lambda r: digest("sampling", mode, r))
            assert len(ordered) >= size
            for row in ordered[:size]:
                prefix = [r for r in by_session[key(row)[:2]] if int(r["turn"]) < int(row["turn"])]
                flip = int(digest("side", mode, row), 16) % 2
                selected.append((digest("order", mode, row), mode, row, prefix, flip, group))
    assert len(selected) == 140
    return sorted(selected)


def blind(case):
    _, _, row, prefix, flip, _ = case
    def pair(r):
        a, b = [r[k] or "∅" for k in ["gold_response", "response"]]
        if flip:
            a, b = b, a
        return r["text"] + " || " + a + " | " + b
    return " > ".join(pair(r) for r in prefix + [row])


def extra(cases, indices):
    from evaluate import tests
    for _, groups in tests("typed", "dev"):
        for g in groups:
            for i in indices:
                row = cases[i - 1][2]
                if key(g[0])[:2] != key(row)[:2]:
                    continue
                sop = g[0]["initial_world"].split(" @save")[0]
                print(i, sop[:4200])


def reveal(cases):
    with (HERE / "blind.csv").open() as f:
        rows = list(csv.DictReader(f))
    output = []
    counts = defaultdict(Counter)
    for i, (case, verdict) in enumerate(zip(cases, rows, strict=True), 1):
        stamp, mode, r, prefix, flip, group = case
        assert int(verdict["index"]) == i
        a, b = verdict["A"], verdict["B"]
        assert a in ("P", "I", "U") and b in ("P", "I", "U")
        gold, model = (b, a) if flip else (a, b)
        label = gold + model
        c = counts[mode, group]
        c[label] += 1
        if r["altered"]:
            c["previously_different"] += 1
        if r["stateEqual"]:
            c["same_final_state"] += 1
        if r["error"]:
            c["refused"] += 1
        if r["first"] is None and not r["ok"]:
            c["same_calls_but_failed"] += 1
        output.append(dict(index=i, code=stamp[:16], mode=mode, group=group, source=r["source"],
                           session=r["session"],turn=r["turn"],gold=gold,prediction=model,
                           prior_diverged=int(r["altered"]),state_equal=int(r["stateEqual"]),
                           same_calls=int(r["first"] is None),rejected=int(bool(r["error"])),
                           strict=int(r["ok"]),content=int(r["content"])))
    with (HERE / "effects.csv").open() as f:
        changes = list(csv.DictReader(f))
    changed = [r for r in output if r["group"] == "draw" and not r["same_calls"]]
    for row, item in zip(changed, changes, strict=True):
        assert row["index"] == int(item["index"])
        assert bool(row["rejected"]) == (item["eroare"] == "refuz")
    print("drawing, different calls", Counter(i["eroare"] for i in changes))
    with (HERE / "verdicts.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    for k, c in sorted(counts.items()):
        print(*k, dict(c))


if __name__ == "__main__":
    command = sys.argv[1]
    cases = pick()
    if command == "blind":
        begin, end = map(int, sys.argv[2:4])
        for i, case in enumerate(cases, 1):
            if begin <= i <= end:
                print(i, blind(case))
    elif command == "board":
        extra(cases, list(map(int, sys.argv[2:])))
    elif command == "calls":
        for i in map(int, sys.argv[2:]):
            _, mode, row, _, _, _ = cases[i - 1]
            print(i, mode, row["text"], row["gold_calls"], row["calls"], row["error"])
    elif command == "reveal":
        reveal(cases)
    else:
        raise SystemExit("Use blind FIRST LAST, board INDEX ..., calls INDEX ... or reveal")
