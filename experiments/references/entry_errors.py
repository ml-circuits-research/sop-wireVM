"""Report the first differing decision separately for matching and changed entry projections."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def diagnose(folder):
    stats=json.loads((folder/"development.json").read_text())
    trace=(folder/"development.jsonl").read_bytes()
    sha=lambda x:hashlib.sha256(x).hexdigest()
    assert sha((folder/"model.zip").read_bytes())==stats["archive"]
    rows=list(map(json.loads,trace.splitlines()))
    assert len(rows)==stats["groups"]["all"]["total"]==20604
    out=dict(weights=stats["archive"],epoch=stats["epoch"],trace=sha(trace))
    for group in ("draw","dialog","supplement"):
        part=[r for r in rows if r["domain"]==group]
        assert len(part)==stats['groups'][group]['total']
        assert sum(r['ok'] for r in part)==stats['groups'][group]['success']
        keys=sorted({r["source"] for r in part}) if group=="supplement" else [group]
        for key in keys:
            sub=[r for r in part if r["source"]==key] if group=="supplement" else part
            ids=lambda z:len({(r["source"],r["session"]) for r in z})
            info=dict(sessions=ids(sub),sessions_with_miss=ids(r for r in sub if not r["ok"]))
            out[key]=info
            for changed in [False,True]:
                population=[r for r in sub if r["altered"]==changed]
                missed=[r for r in population if not r["ok"]]
                first=Counter(r["first"][2] if r["first"] else "identical_calls" for r in missed)
                assert sum(first.values())==len(missed)
                info['different_entry' if changed else 'same_entry']=dict(
                    total=len(population),misses=len(missed),
                    different_exit=sum(not r["stateEqual"] for r in missed),
                    same_visible_reply=sum(bool(r['response']) and r['response']==r['gold_response'] for r in missed),
                    first_by_role=dict(first.most_common()))
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("epochs",type=Path,nargs='+')
    folders=p.parse_args().epochs
    result={f.parent.name+"/"+f.name:diagnose(f) for f in folders}
    assert len(result)==len(folders)
    print(json.dumps(result,indent=2))
