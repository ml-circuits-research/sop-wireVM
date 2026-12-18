"""Compare paired calibration goals only. No provider or training access."""
import argparse
from collections import Counter
from hashlib import sha256
import gzip
import io
import json
from pathlib import Path
from types import SimpleNamespace

from curate import curate, require
from goals import generate
from legacy_audit import VOTES
from review import read_pilot


def rates(facts):
    accepted = facts["accepted"]
    return dict(**facts, yield_per_attempt=accepted/facts["attempts"],
                usd_per_accepted=facts["estimated_usd"]/accepted if accepted else None)


def run(root, teachers):
    old, new, reviews = [], [], []
    for teacher in teachers:
        suffix = "" if teacher == "sonnet" else "-" + teacher
        old.append(root/f"simulated-conversation{suffix}-v1")
        new.append(root/f"simulated-conversation-human-terra-recheck-{teacher}-v1")
        folder=root/"simulated-reviews-v1"/new[-1].name
        vote=folder/"verdicts.csv.gz"
        meta=json.loads((folder/"review.json").read_text())
        require(meta["manifest"]==sha256((new[-1]/"manifest.csv").read_bytes()).hexdigest()
                and meta["sha256"]==sha256(gzip.decompress(vote.read_bytes())).hexdigest()
                and meta["source"]==new[-1].name,"Unbound calibration review")
        reviews.append(vote)
    selection=curate(SimpleNamespace(module=new,verdicts=reviews,judge=["codex-review"],
                                    audit_only=False),io.StringIO())
    goals=list(generate("pilot",5))
    report=dict(seed="pilot",goals=sha256(json.dumps(goals,sort_keys=True).encode()).hexdigest(),
                costs="Unique actor requests, USD estimates including unsuccessful sessions. Offline review excluded.",
                teachers={},selection={k:selection[k] for k in ("totals","reasons","incompatible_inputs")})
    totals=[Counter(),Counter()]
    for teacher, before, after in zip(teachers,old,new,strict=True):
        row={}
        for i,folder in enumerate([before,after]):
            meta=json.loads((folder/"edition.json").read_text())
            require(meta["seed"]=="pilot" and meta["attempted"]["sessions"]==5 and
                    set(meta["families"])=={g["family"] for g in goals} and
                    all(x["attempted"]==1 for x in meta["families"].values()),"Different objectives")
            if i==0:
                accepted=sum(VOTES[t["session"][:8]][int(t["turn"])]=="G"
                             for t in read_pilot(folder)["turns"])
                original=meta["assistant"]["model"]
            else:
                require(meta["assistant"]["model"]==original and meta["design"]=="recheck",
                        "Not a matched replication")
                accepted=sum(t["source"]==folder.name and t["reason"] in ("accepted","duplicate-input")
                             for t in selection["turns"])
            a,r=meta["attempted"],meta["retained"]
            counts=dict(sessions=a["sessions"],verified=r["sessions"],attempts=a["turns"],retained=r["turns"],
                        refusals=a["refusals"],reader_errors=a["readerErrors"],accepted=accepted,
                        estimated_usd=a["unique"]["usd"])
            row[("original","revised")[i]]=dict(**rates(counts),human=meta["human"]["model"],
                teacher=original,protocol=meta["protocol"],families=meta["families"],
                manifest=sha256((folder/"manifest.csv").read_bytes()).hexdigest())
            totals[i].update(counts)
        report["teachers"][teacher]=row
    report.update(original=rates(totals[0]),revised=rates(totals[1]))
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--with-sonnet",action="store_true")
    a=cli.parse_args()
    print(json.dumps(run(a.root,["sol","terra"]+(["sonnet"] if a.with_sonnet else [])),indent=2))
