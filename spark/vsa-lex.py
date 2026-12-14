"""Count literals in already formalized training rows only for the VSA-only streaming run."""
from collections import Counter
from pathlib import Path
import os
import json
import multiprocessing as mp
from wirevm import corpus
from wirevm.sop import parse


def inventory(name):
    counts=Counter()
    n=words=wires=0
    for _,split,ts in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in ts):
            continue
        n+=1
        for t in ts:
            words+=len(t['text'].split())
            for s in t['circuits']:
                for w in parse(s):
                    wires+=1
                    counts.update(v for _,v in w.strings())
    return dict(items=n,words=words,wires=wires),counts


if __name__=='__main__':
    sources=sorted(p.name for p in corpus.ROOT.iterdir()
        if p.name.endswith('-spacy-v1') or p.name.startswith(('dialogue-','instruct-')) and p.name!='dialogue-limits')
    dst=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))/'models'/'vsa-scale'
    dst.mkdir(parents=True,exist_ok=True)
    counts=Counter()
    report={}
    with mp.Pool(5) as pool:
        for name,(stats,c) in zip(sources,pool.map(inventory,sources)):
            counts.update(c)
            report[name]=stats
    vocab=dict(sorted(counts.most_common(24576)))
    (dst/'vocab.json').write_text(json.dumps(vocab))
    print(json.dumps(dict(sources=report,distinct=len(counts),vocabulary=len(vocab),
                          covered=sum(vocab.values()),occurrences=sum(counts.values())),indent=2))
