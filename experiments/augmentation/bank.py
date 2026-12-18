"""Isolated training-only batches from verified SimulatedConversation recipes."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
REF = HERE.parent / "references"
COMPARE = HERE.parent / "compare"
CURATE = HERE.parent / "simulated_conversation"
sys.path.extend(map(str, (REF, COMPARE, HERE.parent / "editor", HERE.parents[1], CURATE)))
from bind import bind
from model import References
from recode import BANK, BINS
from train import source, sha
from curate import EXECUTOR_FORMAT, executor_source


def require(ok, message):
    if not ok:
        raise ValueError(message)


def selected(report):
    executor = report["format"] == EXECUTOR_FORMAT
    if executor:
        sources = report.get("training_sources", {})
        require(sources and list(sources) == [m["source"] for m in report["modules"]]
                and report["judges"] == [] and report["reviews"] == [] and "call_reviews" not in report,
                "Executor-only selection requires explicit training sources and no votes")
        for source in sources.values():
            require(executor_source(source) == source, "Invalid executor-only source")
    else:
        require(report["format"] == "simulated-training-v1" and report["judges"], "A reviewed selection is required")
    eligible = {}
    for row in report["turns"]:
        if executor:
            require(row["source"] in sources and row["judges"] == {} and not row.get("after_error")
                    and "step_review" not in row, "Unexpected source or review")
        if row["example"] == "skip":
            continue
        key = row["source"], row["session"], row["committed_turn"]
        require(key not in eligible and row["example"] in ("context", "target"), "Repeated or invalid recipe")
        if executor:
            require(isinstance(row["committed_turn"], int) and row["committed_turn"] >= 0
                    and not row["rolled_back_steps"] and row["decisions"] > 0
                    and row["attempted"] == row["decisions"] + len(row["rejected_steps"]),
                    "Expected all and only the committed decisions")
            if row["example"] == "target":
                require(row["reason"] == "accepted" and not row.get("structural_problem"),
                        "Invalid executor-only target")
            eligible[key] = row
            continue
        votes = row["judges"]
        partial = row.get("step_review") if row["example"]=="target" else None
        if row["example"] == "target" and row.get("after_error"):
            require(partial is not None, "Recovery requires explicit call review")
        if partial is not None:
            require(row["reason"]=="reviewed-steps" and not row.get("structural_problem")
                    and partial["positions"] and max(partial["positions"]) < row["decisions"]-1
                    and partial["judge"] in report["judges"]
                    and (votes[partial["judge"]]["verdict"]=="context" or row.get("after_error")),
                    "Invalid partial supervision")
        allowed = {"accept"} if row["example"] == "target" and not partial else {"accept", "context"}
        if row["example"]=="context" and row["reason"]=="error-context":
            allowed.add("error-context")
        require(votes.keys() >= set(report["judges"]) and
                all(v["verdict"] in allowed for v in votes.values()), "Unreviewed recipe")
        eligible[key] = row
    return eligible


def select_decisions(gold, counts, keep):
    require(np.array_equal(np.bincount(gold[:,0]),counts), "Wrong decision count")
    require(np.array_equal(gold[:,0],np.repeat(np.arange(len(counts)),counts)), "Unordered decision batch")
    last=np.cumsum(counts)-1
    require(np.array_equal(np.flatnonzero(gold[:,2]==0), last),"STOP must terminate each original program")
    require(len(counts)==len(keep) and all(seq and seq==sorted(set(seq)) and 0<=seq[0]<=seq[-1]<n
            for seq,n in zip(keep,counts)), "Invalid decision mask")
    return gold[np.concatenate([start+np.array(seq,dtype=np.int64) for start,seq in zip(last+1-counts,keep)])]


def encode(groups, report, menu):
    eligible = selected(report)
    stream = sha256()
    lengths, labels, wires, examples = [], [], [], []
    seen = set()
    with subprocess.Popen(["node", str(COMPARE / "encode.mjs"), "typed"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as worker:
        def send(line):
            worker.stdin.write(line)
            worker.stdin.flush()
            reply = worker.stdout.readline()
            require(reply, "Typed encoder exited before replying")
            return json.loads(reply)

        config = send(b"null\n")
        require(config["catalog"] == menu, "The typed training catalogue differs from the live encoder")
        for module in report["modules"]:
            require(config["stamps"] == [module["stamps"][k] for k in ("schema", "menu")],
                    "Selection checked against different schemas or menu")
        # Use the same padding symbol and immutable catalogue order as compare/prepare.py.
        padding = base64.b64encode(bytes(13)).decode()
        symbols = {padding: 0}
        for key in config["constants"]:
            symbols[key] = len(symbols)
        require(len(symbols) == len(menu["public"]) + 1, "Catalogue collision")
        with Path(groups).open("rb") as records:
            for raw in records:
                stream.update(raw)
                group, = json.loads(raw)
                sid = group[0]["source"], group[0]["session"]
                require(sid not in seen, "Repeated group")
                seen.add(sid)
                target, keep = [], []
                for i, row in enumerate(group):
                    key = (*sid, i)
                    require((row["source"], row["session"], row["turn"]) == key and
                            row["module"] == "simulated" and row["split"] == "train" and
                            eligible[key]["example"] == row["example"], "Unexpected training recipe")
                    checked = eligible.pop(key)
                    if row["example"] == "target":
                        examples.append((*sid, checked["turn"]))
                        target.append(checked["decisions"])
                        partial=checked.get("step_review")
                        last=checked["decisions"]-1
                        approved=None if not partial else partial["positions"]+([last] if partial["stop"] else [])
                        require(row.get("learn_steps")==approved,"Selection disagrees with call review")
                        require(not partial or partial["program"]==sha256(row["calls"].encode()).hexdigest(),
                                "Step authorization changed")
                        keep.append(approved if partial else list(range(last+1)))
                result = send(raw)
                require(target and result["parts"] == [["simulated", "train"]] * len(target), "Wrong target count")
                gold = np.asarray(result["gold"], dtype=np.int32)
                gold=select_decisions(gold,target,keep)
                gold[:, 0] += len(lengths)
                mapping = np.array([symbols.setdefault(k, len(symbols)) for k in result["bank"]], dtype=np.int32)
                labels.append(gold)
                lengths.extend(result["lens"])
                wires.append(mapping[result["wires"]])
        worker.stdin.close()
        require(worker.wait() == 0 and stream.hexdigest() == report["stream_sha256"], "Selection digest mismatch")
    require(labels and all(r["example"] == "context" for r in eligible.values()), "Missing approved training examples")
    require(len(examples) == report["totals"]["target"] and
            len(seen) == report["totals"]["training_sessions"], "Wrong selection totals")
    unpacked = [base64.b64decode(s, validate=True) for s in symbols]
    require(all(len(x) >= 13 and len(x) % 12 == 1 for x in unpacked), "Invalid wire feature width")
    return dict(
        sizes=np.array([len(x) // 12 for x in unpacked], dtype=np.int32),
        types=np.array([x[0] for x in unpacked], dtype=np.uint8),
        features=np.frombuffer(b"".join(x[1:] for x in unpacked), dtype="<u4").reshape(-1, 3),
        wire=np.concatenate(wires), lens=np.array(lengths, dtype=np.int32),
        gold=np.concatenate(labels), examples=examples,
    )


def recode(samples, menu, encoding, roles):
    spec = dict(constants=len(menu["public"]), positions=menu["positions"], bins=BINS)
    with tempfile.TemporaryDirectory(prefix="wirevm-augmentation-") as tmp:
        path = Path(tmp)
        samples["features"].astype("<u4", copy=False).tofile(path / "triples")
        samples["sizes"].astype("<u4", copy=False).tofile(path / "sizes")
        subprocess.run(["node", str(REF / "recode.mjs"), tmp, json.dumps(spec)], check=True)
        positions = np.fromfile(path / "positions", dtype="<i4")
        size = spec["constants"]
        require(np.array_equal(positions[1:1+size], np.arange(size)), "Wrong catalogue positions")
        lens = samples["lens"]
        expected = np.arange(lens.sum()) - np.repeat(lens.cumsum() - lens, lens) + size
        found = positions[samples["wire"]]
        require(np.all((found == expected) | (found == -1)), "Wrong session addresses")
        features = np.fromfile(path / encoding, dtype="<u4").reshape(-1, 3)
        offsets = np.fromfile(path / "starts", dtype="<u4").astype(np.int64)
        edges = np.fromfile(path / "edge", dtype="<u4").reshape(-1, 2)
    require(features.shape == samples["features"].shape and len(offsets) == len(positions)+1
            and offsets[-1] == len(edges), "Incomplete reference data")
    if encoding == "separate":
        return features, None, None, {}
    # The role number is a learned embedding index. Re-enumerating only the
    # roles in this small stream would silently change almost every index.
    mapping = {code: i+1 for i, code in enumerate(roles)}
    require(mapping and len(mapping) == len(roles), "A linked model requires its exact role table")
    # propagation.mjs maps a previously unseen role to row 0. Keep its
    # forward and inverse vectors neutral in the paired training loop.
    role = np.array([mapping.get(int(r), 0) for r in edges[:, 1]], dtype=np.int32)
    unknown, counts = np.unique(edges[role == 0, 1], return_counts=True)
    missing = {str(k): int(n) for k, n in zip(unknown, counts, strict=True)}
    return features, offsets, np.stack([edges[:, 0], role], axis=1).astype(np.int32), missing


class AugmentationBank(References):
    """Use the native References.batch without opening References' corpus arrays."""

    def __init__(self, base, groups, report):
        self.variant = base.variant
        self.encoding = "linked" if self.variant == "twice" else self.variant
        require(self.encoding in ("linked", "separate"), "Expected linked, twice or separate")
        self.menu, self.roles = base.menu, list(base.roles)
        self.constants = len(self.menu["public"])
        report_raw = Path(report).read_bytes()
        selection = json.loads(report_raw)
        d = encode(groups, selection, self.menu)
        self.examples = d["examples"]
        self.sizes, self.types = d["sizes"], d["types"]
        self.lens, self.wire, self.gold = d["lens"], d["wire"], d["gold"]
        self.actions = np.bincount(self.gold[:, 0])
        self.starts = self.lens.cumsum() - self.lens
        self.before = self.actions.cumsum() - self.actions
        self.train = np.arange(len(self.lens))
        self.dev = np.zeros(len(self.lens), dtype=bool)
        require(self.gold.shape == (selection["totals"]["target_decisions_with_stop"],
                                    3 + max(map(len, self.menu["slots"]))) and
                len(self.actions) == len(self.lens) and self.lens.max() <= self.menu["positions"] and
                self.actions.min() >= 1 and self.lens.sum() == len(self.wire), "Inconsistent training arrays")
        features, self.offset, self.edges, unknown = recode(d, self.menu, self.encoding, self.roles)
        # Bind the separate stream directly. Do not present a new corpus as the
        # old signed edition to the base loader or modify its cache.
        start = self.sizes.cumsum() - self.sizes
        device = base.vectors.device
        self.vectors = torch.from_numpy(bind(features, start)).to(device)
        terms = np.zeros((len(start), self.sizes.max()), dtype=np.int16)
        rows = np.repeat(np.arange(len(start)), self.sizes)
        terms[rows, np.arange(len(features)) - start[rows]] = features[:, 2]
        self.terms = torch.from_numpy(terms).to(device)
        if hasattr(base, "types"):
            n = 1 + self.constants
            require(np.array_equal(self.types[:n], base.types[:n]) and
                    np.array_equal(self.sizes[:n], base.sizes[:n]) and
                    torch.equal(self.vectors[:n], base.vectors[:n]), "Different catalogue features")
            width = int(self.sizes[:n].max())
            require(torch.equal(self.terms[:n, :width], base.terms[:n, :width]), "Different catalogue term order")
        self.metadata = dict(
            variant=self.variant, requests=len(self.train), decisions=len(self.gold), sessions=len({x[:2] for x in self.examples}),
            roles=len(self.roles), role_digest=sha256(json.dumps(self.roles).encode()).hexdigest(),
            unknown_edges_in_symbol_table=unknown,
            selection=sha256(report_raw).hexdigest(), stream=selection["stream_sha256"],
            implementation={p.name: sha(p) for p in (Path(__file__), COMPARE/"encode.mjs", REF/"recode.mjs",
                            REF/"space.mjs", CURATE/"curate.py", CURATE/"curate.mjs")},
        )


def cpu_layout(variant):
    """Inspect only the signed menu and the original role-code order for CPU preflight."""
    info, menu = source("typed")
    spec = json.loads((BANK / "verified.json").read_text())
    require(info["arrays"]["wire.npz"] == spec["input"], "Mismatched original data")
    for name, value in spec["source"].items():
        require(sha(REF / name) == value, f"Different recoder {name}")
    roles = []
    if variant != "separate":
        require(sha(BANK / "edge") == spec["arrays"]["edge"], "Unverified role table")
        roles = np.unique(np.fromfile(BANK / "edge", dtype="<u4").reshape(-1, 2)[:, 1]).tolist()
    return SimpleNamespace(menu=menu, roles=roles, variant=variant, vectors=torch.empty(0, device="cpu"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--groups", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--variant", choices=("linked", "twice", "separate"), default="linked")
    args = parser.parse_args()
    data = AugmentationBank(cpu_layout(args.variant), args.groups, args.report)
    print(json.dumps(data.metadata, indent=2))
