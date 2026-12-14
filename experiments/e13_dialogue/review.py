"""Keep open conversation judgments and objectively constrained one-value requests separate."""
import argparse
import csv
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json
import re

root=Path(__file__).parent


def check(rows,answers):
    evaluated=[]
    for i,(case,out) in enumerate(zip(rows,answers,strict=True),1):
        response=out['text']
        if case['group']=='exact':
            expected=case['criterion'].casefold()
            words=re.findall(r"\w+(?:['’-]\w+)*",response.casefold())
            verdict='correct' if words==[expected] else 'extra' if expected in words else 'wrong'
        else:
            verdict=None
        evaluated.append((i,case,response,verdict))
    return evaluated


def score(path,natural,awkward):
    with (root/'cases.csv').open() as f:
        cases=list(csv.DictReader(f))
    responses=json.loads(path.read_text())
    items=check(cases,responses)
    human={i for i,_,_,v in items if v is None}
    assert (natural|awkward)<=human and not (natural&awkward)
    stats={k:Counter() for k in ('social','memory','exact')}
    with path.with_name(path.stem+'-review.csv').open('w') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['session','turn','group','verdict','sha256'])
        for i,r,response,v in items:
            if v is None:v='natural' if i in natural else 'awkward' if i in awkward else 'wrong'
            stats[r['group']][v]+=1
            wr.writerow([r['session'],r['turn'],r['group'],v,sha256((r['user']+'\n'+response).encode()).hexdigest()])
    print(path,stats)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--natural',nargs='+',type=int)
    ap.add_argument('--awkward',nargs='+',type=int)
    args=ap.parse_args()
    score(root/(args.file+'.json'),set(args.natural or []),set(args.awkward or []))
