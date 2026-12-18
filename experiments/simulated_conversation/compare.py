"""Use the reviewed training recipes and typed targets. Never score a model."""
from functools import lru_cache
from hashlib import file_digest
from pathlib import Path
import json
import random
import sys

import numpy as np
from recipes import DEST, episodes, fingerprint, reserved, supplements
from wirevm.sop import parse


@lru_cache(maxsize=16384)
def heads(circuit):
    # SOP slots only. Reuse the original readings, including their mistakes.
    return frozenset(w.get("head").casefold() for sentence in circuit.split(" || ")
                     for w in parse(sentence) if w.type == "syntax.nominal" and w.get("head"))


def noun_lexicon():
    return {w.get("word").casefold() for p in sorted(Path("worlds/k.words/shards").glob("*.sop"))
            for w in parse(p.read_text()) if w.type == "k.words.sense" and w.get("pos") == "noun"}


def train_rows(stamps):
    for group in episodes(("train",)):
        if any(map(reserved, group)):
            continue
        for row in group:
            if row["example"] != "context":
                yield row["syntax"]
    for group in supplements(stamps, ("train",)):
        for row in group:
            yield row["syntax"]


def verify(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Training edition changed: {path.name}")


def compare(inputs):
    src = DEST / "typed"
    meta = json.loads((src / "prepared.json").read_text())
    verify(src / "menu.json", meta["menu"])
    verify(src / "wire.npz", meta["arrays"]["wire.npz"])
    menu = json.loads((src / "menu.json").read_text())
    assert menu["stamps"] == inputs["stamps"]
    ops = menu["catalog"]["ops"]
    with np.load(src / "wire.npz", allow_pickle=False) as data:
        assert meta["dataset"] == str(data["digest"]) == fingerprint()
        train = np.flatnonzero(~data["dev"])
        gold = data["gold"]
    assert len(train) == sum(m[0] for m in meta["modules"].values())
    ends = np.flatnonzero(gold[:, 2] == 0)
    assert np.array_equal(gold[ends, 0], np.arange(len(ends)))
    offsets = np.r_[0, ends + 1]

    pilot = [r for r in inputs["rows"] if r["program"]]
    picked = set(random.Random(inputs["seed"]).sample(range(len(train)), len(pilot)))
    lexicon = noun_lexicon()

    class Distinct:
        def __init__(self):
            self.count = 0
            self.heads = set()
            self.programs = set()

        def include(self, syntax, signature):
            self.heads.update(heads(syntax))
            self.programs.add(signature)
            self.count += 1

        def report(self):
            return dict(turns=self.count, nominalHeads=len(self.heads), nouns=len(lexicon & self.heads),
                        programs=len(self.programs))

    all_train, matched, sample = Distinct(), Distinct(), Distinct()
    for i, (row, syntax) in enumerate(zip(train, train_rows(menu["stamps"]), strict=True)):
        seq = gold[offsets[row]:ends[row], 2]
        pattern = tuple(ops[k] for k in seq)
        all_train.include(syntax, pattern)
        if i in picked:
            matched.include(syntax, pattern)
    for row in pilot:
        signatures = tuple(w.type for w in parse(row["program"]))
        assert all(k in ops for k in signatures)
        sample.include(row["syntax"], signatures)
    return dict(trainingDataset=meta["dataset"], trainingWeightsApplied=False, seed=inputs["seed"],
                confirmedCommitted=sample.report(), equalCountTrain=matched.report(), allTrain=all_train.report(),
                unseenInTrain=dict(nominalHeads=len(sample.heads - all_train.heads),
                                   nouns=len(lexicon & (sample.heads - all_train.heads)),
                                   programs=len(sample.programs - all_train.programs)))


if __name__ == "__main__":
    print(json.dumps(compare(json.load(sys.stdin))))
