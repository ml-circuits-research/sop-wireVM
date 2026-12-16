"""Derive naturally phrased final targets from every compatible assistant turn in the training splits."""
import csv,json
from collections import Counter
from pathlib import Path
from select_wiki import blocked,norm,corpus
from prepare_mix import positions
root=Path(__file__).resolve().parent
domains=('simple-everyday-v1','everyday-spacy-v1')
def conversation(name,stats=None):
    if stats is None:stats=Counter()
    deny=blocked()
    with (root.parent/'e30_review/scenarios.csv').open() as f:deny.update(norm(r['opening']) for r in csv.DictReader(f))
    with (root.parent/'e32_context/questions.csv').open() as f:deny.update(norm(r[k]) for r in csv.DictReader(f) for k in ['question','reworded'])
    for uid,split,ts in corpus.load(name):
        if split!='train':continue
        assert all(t['role']==('user','assistant')[j%2] for j,t in enumerate(ts))
        for j in range(1,len(ts),2):
            stats['available']+=1
            # Retain as many intact exchanges as the deployed interface permits.
            part=ts[:j+1]
            while len(part)>2 and (sum(map(positions,part[:-1]))+1>88 or sum(map(positions,part))>160):
                part=part[2:]
            if any(not v['circuits'] or not all(v['circuits']) for v in part):
                stats['reading']+=1
                continue
            if sum(map(positions,part[:-1]))+1>88 or sum(map(positions,part))>160:
                stats['length']+=1
                continue
            if any(norm(v['text']) in deny for v in part[::2]):
                stats['held_prompt']+=1
                continue
            stats['used']+=1
            yield f'{uid}/{j}',part
