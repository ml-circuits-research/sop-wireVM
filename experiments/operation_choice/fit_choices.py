"""Fit a shared full-call check and freeze all policies before scoring any of them."""
import json
import sys
import numpy as np

from candidates import collect, unpack, SPLITS
from partition import OUT, HERE, PLAN, sha, load
from wirevm.tools.operation_choice import variants, Choice, best


def generate(split):
    items,answers = unpack(split)
    print(split,len(items),'selected',flush=True)
    quotes = collect(split,items)
    batches = []
    for key,(c,r) in items.items():
        candidates = list(variants(c,r,quotes[key],key[1]))
        assert bool(r.proposal) == any(not a.additions for a in candidates)
        batches.append((key,candidates))
    return batches,answers


def fit():
    from experiments.discourse.fit import train
    batches,answers = generate('train')
    samples = []
    for key, options in batches:
        record = answers[key]
        for c in options:
            good = bool(record and record[0]==c.method and record[1]==c.arguments)
            samples.append([good,*c.features])
    data = np.asarray(samples,np.float32)
    weights = train(data[:,1:],data[:,0].astype(np.uint8),'choice')
    path = OUT/'choice.npz'
    np.savez_compressed(path,**weights)
    report = dict(protocol=PLAN,selected=len(batches),complete=len(data),exact=int(data[:,0].sum()),
        with_addition=sum(bool(c.additions) for _,cs in batches for c in cs),
        correct_addition=sum(bool(c.additions and answers[key] and c.method==answers[key][0] and
                                   c.arguments==answers[key][1]) for key,cs in batches for c in cs),
        max_candidates=max(len(cs) for _,cs in batches),features=data.shape[1]-1,
        weights=sha(path.read_bytes()),size=path.stat().st_size)
    print(report,flush=True)
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')


def freeze():
    meta = load(HERE/'fit.json')
    path = OUT/'choice.npz'
    assert meta['protocol']==PLAN and meta['weights']==sha(path.read_bytes())
    with np.load(path,allow_pickle=False) as pkg:
        scorer = Choice(pkg)
    stamp = dict(protocol=PLAN,weights=meta['weights'],held={})
    for split in SPLITS[1:]:
        batches,answers = generate(split)
        assert not answers
        scores = scorer.score([c for _,cs in batches for c in cs])
        decisions = []
        offset = 0
        for (n,i),cs in batches:
            subset = scores[offset:offset+len(cs)]
            offset += len(cs)
            chosen,prob = best(cs,subset)
            parent = next((float(p) for c,p in zip(cs,subset,strict=True) if not c.additions),None)
            decisions.append([n,i,parent,prob,chosen.additions if chosen else None])
        assert offset == len(scores)
        raw = json.dumps(decisions,separators=(',',':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        stamp['held'][split] = dict(sha256=sha(raw),selected=len(decisions),variants=offset)
        print(split,stamp['held'][split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(stamp,indent=2)+'\n')


if __name__=='__main__':
    dict(fit=fit,freeze=freeze)[sys.argv[1]]()
