"""Evaluate all frozen, induced lexical tests on observed A–B–A' triples."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
from wirevm.tools.labyrinth import Policy,dialogs
from wirevm.tools.labyrinth.mining import prefixes, norm


def measure(policy,data):
    families = policy.model['families']
    triples = 0
    freq, n, hits = Counter(),Counter(),Counter()
    for uid,turns in data:
        policy.check_split(uid,turns)
        for a,b,c in zip(turns,turns[1:],turns[2:]):
            if not (a.role==c.role!=b.role and a.readable and b.readable and c.readable):
                continue
            triples += 1
            novel = {norm(s.value) for s in c.slots}-{norm(s.value) for t in (a,b) for s in t.slots}
            freq.update(novel)
            for family in prefixes(b.sentences[-1]):
                if family in families:
                    n[family] += 1
                    hits.update((family,w) for w in novel)
    if not triples:
        raise ValueError('empty evaluation')
    rows = []
    for family, evidence in families.items():
        for e in evidence:
            w = e['literal']
            f = hits[family,w]
            ref = freq[w]
            rows.append(dict(family=family,literal=w,train=e,n=n[family],hits=f,total=ref,
                        lift=f*triples/(n[family]*ref) if n[family]*ref else None))
    return dict(triples=triples, probes=len(rows), observed_families=len(n),
                probes_with_hits=sum(r['hits']>0 for r in rows),
                note='Overlapping, training-selected tests. Descriptive enrichment, not causal effect.',results=rows)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',type=Path,required=True)
    ap.add_argument('--modules',type=int,nargs='+',required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    if len(set(args.modules))!=len(args.modules) or min(args.modules)<0:
        ap.error('use distinct nonnegative modules')
    report=measure(Policy.load(args.model),dialogs(args.modules))
    report.update(modules=args.modules,model_sha256=hashlib.sha256(args.model.read_bytes()).hexdigest())
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print({k:v for k,v in report.items() if k!='results'})


if __name__=='__main__':
    main()
