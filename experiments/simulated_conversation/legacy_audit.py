"""Recount the independent review from immutable pilot modules. No API or model."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import csv
import gzip
import json
import sys
from review import read_pilot
from wirevm.sop import parse

# Positions and verdicts supplied by the independent reviewer, zero-based.
# G good, A ambiguous, W wrong. Preserve these as judgments, not annotations.
VOTES={
    "37340887":"GWGGG",
    "6a5ab884":"GWGG",
    "a715d35d":"GAWAWGGGGGGG",
    "8f36fb8c":"GGGGWWA WGGWA".replace(" ",""),
    "32211b21":"GAGWGGA",
}

def calculate(root):
    blind_path=root/"simulated-reviews-v1/legacy-pilot-control/second-review.csv.gz"
    if blind_path.exists():
        with gzip.open(blind_path,"rt") as source:
            blind_rows=list(csv.DictReader(source))
    else:
        blind_rows=[]
    blind={(r["session"],int(r["turn"])):r["verdict"] for r in blind_rows}
    assert len(blind)==len(blind_rows)
    judgments=Counter()
    disagreements=[]
    agreed=set()
    rows=[]
    costs=[]
    flags=Counter()
    errors=Counter()
    signatures=defaultdict(list)
    for suffix in ("","-sol","-terra"):
        folder=root/f"simulated-conversation{suffix}-v1"
        j=json.loads((folder/"edition.json").read_text())
        d=read_pilot(folder)
        a=j["attempted"]
        costs.append(dict(module=folder.name,sessions=a["sessions"],turns=a["turns"],
                          usd=a["unique"]["usd"],manifest=sha256((folder/"manifest.csv").read_bytes()).hexdigest()))
        ids={w.id for r in d["catalog"] for w in parse(r["sop"])}
        previous={}
        for st,c in zip(d["steps"],d["contexts"],strict=True):
            assert all(st[k]==c[k] for k in ("session","turn","step"))
            key=(st["session"],st["turn"])
            if st["action"]:
                targets=ids|{w.id for w in parse(c["public_before"])}
                links=[s.split('=$',1)[1] for s in st["action"].split() if '=$' in s]
                assert links and set(links)<=targets
                flags["executed"]+=1
                flags["references"]+=len(links)
                flags[st["status"]]+=1
            if st["after_rejection"]=="true":
                flags["after_refusal"]+=1
                flags["unchanged_after_refusal"]+=int(previous[key]==c["public_before"])
            previous[key]=c["public_before"]
            if st["error"] and key[0].startswith("8f36fb8c") and int(key[1]) in (4,7,10):
                errors[st["error"]]+=1
        for r in d["turns"]:
            k=r["session"][:8]
            i=int(r["turn"])
            v=VOTES[k][i]
            rows.append((k,i,v,r["text"]))
            if blind_rows:
                other=blind.pop((r["session"],i))
                assert other in ("good","ambiguous","wrong")
                judgments[other]+=1
                if other[0].upper()!=v:
                    disagreements.append(dict(id=f"{k}/T{i}",first=v,second=other))
                elif v=="G":
                    agreed.add((r["text"],r["public_context"]))
            if v=="G":
                signatures[(r["text"],r["public_context"])].append(dict(id=f"{k}/T{i}",
                    program=r["program"],world=sha256(r["after"].encode()).hexdigest(),response=r["response"]))
            if k=="8f36fb8c" and i==8:
                assert "frames.match field=$field.place" in r["public_context"] and "field=$field.city" in r["program"]
    assert len(set((k,i) for k,i,_,_ in rows))==len(rows)==sum(map(len,VOTES.values()))
    good=sum(v=="G" for _,_,v,_ in rows)
    attempted=sum(x["turns"] for x in costs)
    assert not blind
    independent=None if not blind_rows else dict(
        sha256=sha256(gzip.decompress(blind_path.read_bytes())).hexdigest(), counts=judgments,
        same_verdict=len(rows)-len(disagreements), disagreements=disagreements,
        agreed_good=good-sum(t["first"]=="G" for t in disagreements),
        distinct_agreed_good_inputs=len(agreed))
    return dict(independent=independent,sources=costs,attempted_turns=attempted,retained_turns=len(rows),
                reviewer=dict(labels=VOTES,counts=Counter(v for _,_,v,_ in rows),
                              distinct_good_texts=len({t for _,_,v,t in rows if v=="G"}),
                              distinct_good_inputs=len(signatures)),
                duplicated_good_inputs=[v for v in signatures.values() if len(v)>1],
                decisions=flags,carpenter_refusals=errors,
                per_attempted_turn=good/attempted,usd_per_good_turn=sum(x["usd"] for x in costs)/good)

if __name__=="__main__":
    print(json.dumps(calculate(Path(sys.argv[1])),indent=2))
