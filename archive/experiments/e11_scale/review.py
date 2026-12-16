"""Record a human-readable verdict for each short probe after inspecting its actual answer."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from collections import Counter


def record(path,grades,suite='short'):
    replies=json.loads((path/(suite+'.json')).read_text())['replies']
    verdicts=dict(u='useful',p='partial',a='abstain',x='wrong')
    if len(grades)!=len(replies) or not set(grades)<=set(verdicts):
        raise ValueError('supply one of u,p,a,x per reply')
    with (path/(suite+'-review.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['session','turn','verdict','sha256'])
        for r,letter in zip(replies,grades,strict=True):
            digest=sha256((r['user']+'\n'+r['reply']).encode()).hexdigest()
            w.writerow([r['session'],r['turn'],verdicts[letter],digest])
    print(path.name,Counter(verdicts[k] for k in grades))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('wave',type=int)
    ap.add_argument('grades')
    modes=ap.add_mutually_exclusive_group()
    modes.add_argument('--matched',action='store_true')
    modes.add_argument('--pure',action='store_true')
    ap.add_argument('--suite',default='short',choices=['short','opening','dialogue','site','transfer','follow'])
    args=ap.parse_args()
    prefix='matched' if args.matched else ('pure' if args.pure else 'wave')
    record(Path(__file__).parent/f'{prefix}-{args.wave}',args.grades.replace(' ',''),args.suite)
