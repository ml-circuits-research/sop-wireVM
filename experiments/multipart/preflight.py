"""Check frozen target reachability with the unchanged typed training encoder, without fitting."""
import argparse
from collections import Counter
from itertools import groupby, islice
import json
from pathlib import Path
import subprocess

from generate import ROOT, SOURCE, bulk, checked, digest


def groups(folder, edition, split):
    # The native supplemental-module branch initializes a blank editor and
    # replays its context. One target is expected at the end of each episode.
    rows = (r for r in bulk.read_archive(folder, edition) if r["split"] == split and "example" in r)
    for _, group in groupby(rows, key=lambda r: r["session"]):
        seq = []
        for row in group:
            checked(row["source"] == SOURCE and int(row["turn"]) == len(seq), "Unexpected row order")
            row["module"] = "multipart"
            seq.append(row)
        checked(seq[-1]["example"] == "target" and all(r["example"] == "context" for r in seq[:-1]),
                "Expected precisely one target after context")
        yield seq


def preflight(folder):
    edition = json.loads((folder / "edition.json").read_text())
    checked(edition["source"] == SOURCE and edition["manifest_sha256"] == digest((folder / "manifest.csv").read_bytes()),
            "Incorrect edition")
    with subprocess.Popen(["node", "experiments/compare/encode.mjs", "typed"], cwd=ROOT, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def send(data):
            proc.stdin.write(json.dumps(data) + "\n")
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())

        try:
            checked(send(None)["stamps"] == [edition["runtime"][k] for k in ("schema", "menu")],
                    "Typed training menu or schema differs")
            for split in bulk.SPLITS:
                episodes = groups(folder, edition, split)
                stats = Counter()
                while batch := list(islice(episodes, 16)):
                    coded = send(batch)
                    targets = [g[-1] for g in batch]
                    checked(coded["lens"] == [int(r["positions"]) for r in targets], "Input mismatch")
                    checked(coded["parts"] == [["multipart", split]] * len(targets), "Wrong split or module")
                    checked([code for _, code in coded["language"]] == [r["calls"] for r in targets],
                            "Different target program after encoding")
                    stops = [g[0] for g in coded["gold"] if g[2] == 0]
                    checked(stops == list(range(len(batch))), "Expected one STOP per target and none for context")
                    stats.update(targets=len(targets), decisions=len(coded["gold"]), stops=len(stops),
                                 prior_turns=sum(len(g) - 1 for g in batch))
                expected = edition["summary"]["stats"][split]
                checked(stats["targets"] == expected["target_requests"] and stats["prior_turns"] == expected["context_rows"],
                        "Incomplete coverage")
                print(split, json.dumps(stats))
        finally:
            proc.stdin.close()
            checked(proc.wait() == 0, "Native encoder failure")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    preflight(parser.parse_args().edition)
