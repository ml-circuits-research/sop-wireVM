"""Find justified parent classes before reading the reference. Retain evidence only."""
from collections import Counter
import csv
import gzip
import json
import os
from pathlib import Path
from time import perf_counter

from wirevm import corpus
from wirevm.tools.ontology import Inference

ROOT = Path(__file__).parent
WORK = Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))/'e44'
SOURCE = 'commons-isa-v1'


def discover(reason):
    counts = Counter()
    matches, review = [], []
    inputs = [(uid, turns) for uid, split, turns in corpus.load(SOURCE) if split=='train']
    start = perf_counter()
    for uid, turns in inputs:
        prompt = turns[0]
        if len(prompt['circuits'])==1 and prompt['circuits'][0]:
            status, candidates = reason.descriptions(prompt['circuits'][0])
        else:
            status, candidates = 'unsupported', {}
        # Only this validation stage may see the gold sentence.
        reply = turns[1]
        pair = None
        if candidates and len(reply['circuits'])==1 and reply['circuits'][0]:
            pair = reason.match_description(candidates, reply['circuits'][0])
        if pair:
            proof = candidates[pair]
            if not reason.verify_path(pair, proof):
                raise ValueError(f'bad taxonomy proof for {uid}')
            status = 'direct' if proof['via']=='given' else 'inferred'
            matches.append([SOURCE, uid, proof['topic'], *pair, ' '.join(proof['from']), status])
        else:
            if candidates:
                status = 'no_unique_match'
            review.append((uid,status))
        counts[status] += 1
    elapsed = perf_counter()-start
    WORK.mkdir(parents=True,exist_ok=True)
    for cause in sorted({why for _,why in review}):
        cases = [(uid,why) for uid,why in review if why==cause]
        for i in range(0,len(cases),999):
            with gzip.open(WORK/f'review-{cause}-{i//999}.csv.gz','wt',newline='') as f:
                csv.writer(f).writerows([['id','reason'],*cases[i:i+999]])
    report = dict(train=len(inputs),counts=counts, matched=len(matches),
                  distinct_pairs=len({tuple(r[3:5]) for r in matches}),
                  distinct_inferred=len({tuple(r[3:5]) for r in matches if r[-1]=='inferred'}),
                  seconds=round(elapsed,4),engine_queries=reason.engine.calls)
    return report,matches


if __name__=='__main__':
    report,rows = discover(Inference())
    print(report)
    (ROOT/'descriptions.json').write_text(json.dumps(report, indent=2)+'\n')
    with (WORK/'evidence.csv').open('w') as f:
        csv.writer(f).writerows([['source','item','topic','child','parent','edges','support'],*rows])
