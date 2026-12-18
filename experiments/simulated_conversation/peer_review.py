"""Verify independent ballots against one replayed edition. Do not train."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
from curate import Edition, HERE, digest, line, replay, require, verdicts


def bind(turn, data, actors, prompt):
    row = turn["row"]
    key = data["key"]
    judge = key["judge"]
    require(all(judge[k] != a[k] for a in actors for k in ("model", "upstream")), "Self review")
    require(key["session"] == row["session"] and key["turn"] == int(row["turn"]), "Verdict attached to another turn")
    require(key["prompt"] == prompt, "Changed review prompt")
    evidence = [row[k] for k in ("before","text","syntax","public_context","program","after","response")]
    require(key["evidence"] == digest(line(evidence).strip().encode()), "Changed evidence")
    ballot = data["ballot"]
    require(ballot["verdict"] in {"accept","context","reject","unscored"}, "Unknown verdict")
    require(all(isinstance(ballot[k],str) and ballot[k].strip() for k in ("expected","reason")), "No explanation")
    return [row["session"], int(row["turn"]), judge["model"], ballot["verdict"],
            ballot["reason"], " ".join(ballot["expected"].split()), key["evidence"]]


def audit(source, audit_dir, out, date):
    edition = Edition(source)
    require(edition.info.get("purpose") == "training", "Only synthetic training sessions")
    require(out.resolve() != source.resolve() and not out.exists(), "Use a fresh review directory")
    prompts = subprocess.check_output(["node", "--input-type=module", "-e",
        "import {intentPrompt,checkPrompt} from './experiments/simulated_conversation/peer.mjs';process.stdout.write(JSON.stringify([intentPrompt,checkPrompt]))"],
        cwd=HERE.parents[1])
    actors = [edition.info[k] for k in ("human","assistant")]
    writer_data = io.StringIO(newline="")
    writer = csv.writer(writer_data,lineterminator="\n")
    writer.writerow(["session","turn","judge","verdict","reason","expected","evidence_sha256"])
    counts, compared = Counter(), Counter()
    primary = source.parent / "simulated-reviews-v1" / source.name / "verdicts.csv.gz"
    approved,_ = verdicts([primary],["codex-review"],False)
    judge = None
    with subprocess.Popen(["node",str(HERE/"curate.mjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
        for meta,batch in edition.sessions():
            checked = replay(child,batch)
            for turn,ctrl in zip(batch["turns"],checked,strict=True):
                row = turn["row"]
                if "skip" in ctrl:
                    counts[ctrl["skip"]] += 1
                    continue
                data = json.loads((audit_dir/meta["session"]/(row["turn"]+".json")).read_text())
                record = bind(turn,data,actors,digest(prompts))
                if judge is None:
                    judge = data["key"]["judge"]
                require(judge == data["key"]["judge"], "Multiple reviewers in one edition")
                base = approved.pop(tuple(record[:2]))
                require(set(base)=={"codex-review"}, "Unexpected primary judge")
                compared[base["codex-review"]["verdict"]+" / "+record[3]] += 1
                counts[record[3]] += 1
                writer.writerow(record)
        child.stdin.close()
        require(child.wait()==0 and not approved, "Incomplete independent review")
    raw=writer_data.getvalue().encode()
    require(raw.count(b"\n")<=1000, "Split the review first")
    report=dict(date=date,source=edition.stamp,judge=judge,prompts=json.loads(prompts),
                purpose="secondary review only",counts=counts,primary_then_peer=compared,
                primary_sha256=digest(gzip.decompress(primary.read_bytes())),sha256=digest(raw))
    out.mkdir(parents=True)
    (out/"secondary.csv.gz").write_bytes(gzip.compress(raw,mtime=0))
    (out/"review.json").write_text(json.dumps(report,indent=2)+"\n")
    print(source.name,dict(counts),dict(compared))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ["source","audit_dir","out"]:
        parser.add_argument(name,type=Path)
    parser.add_argument("--date",required=True)
    audit(**vars(parser.parse_args()))
