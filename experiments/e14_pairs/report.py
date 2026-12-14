"""Grades of free responses are contextual. Exact value checks ignore punctuation and case."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import argparse
import sys
import json
import re
import csv
root=Path(__file__).parent
old=root.parent/'e13_dialogue'
sys.path.insert(0,str(old))
from review import score

def load(path):
    with ((old if path.stem=='short' or old in path.parents else root)/'cases.csv').open() as f:
        cases=list(csv.DictReader(f))
    responses=json.loads(path.read_text())
    grades=path.with_name(path.stem+'-review.csv')
    with grades.open() as f:g=list(csv.DictReader(f))
    for u,r,v in zip(cases,responses,g,strict=True):
        assert sha256((u['user']+'\n'+r['text']).encode()).hexdigest()==v['sha256']
        assert all(u[k]==v[k] for k in ('group','turn','session'))
    return cases,responses,g

def norm(text):
    return ' '.join(re.findall(r'\w+',text.casefold()))

def evaluate(path):
    cases,responses,g=load(path)
    result={k:dict(Counter(t['verdict'] for t in g if t['group']==k)) for k in ('social','memory','exact')}
    history=set()
    previous=None
    stats=Counter()
    for case,r in zip(cases,responses,strict=True):
        if case['turn']=='1':
            history.clear()
            previous=None
        text=norm(r['text'])
        sentences=[norm(s) for s in r.get('sentences',[])]
        stats['turns']+=1
        stats['valid']+=int(r.get('valid',False))
        stats['errors']+=int('error' in r)
        stats['trimmed']+=int(bool(r.get('trimmed',0)))
        stats['drift']+=r.get('drift',0)
        stats['stops']+=int(r.get('status')=='repeat-stop')
        stats['loops']+=int(len(set(sentences))!=len(sentences))
        stats['adjacent_repeat']+=int(bool(text) and text==previous)
        stats['any_prior_repeat']+=int(bool(text) and text in history)
        history.add(text)
        previous=text
    result['generation']=dict(stats)
    if not path.stem.startswith('base-'):
        base=old/'aligned-4000/rvss.json' if path.stem=='short' else root/('base-'+path.name)
        _,_,ref=load(base)
        for k in ['social','memory','exact']:
            selected=[(x['verdict'] in ('natural','correct'),y['verdict'] in ('natural','correct')) for x,y in zip(ref,g) if x['group']==k]
            result[k]['gains']=selected.count((False,True))
            result[k]['losses']=selected.count((True,False))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('file',nargs='?')
    parser.add_argument('--natural',type=int,nargs='+')
    parser.add_argument('--awkward',type=int,nargs='+')
    args=parser.parse_args()
    if args.file:
        import review
        path=root/(args.file+'.json')
        review.root=old if path.stem=='short' or old in path.parents else root
        score(path,set(args.natural or ()),set(args.awkward or ()))
    else:
        names=sorted(p.with_name(p.name.replace('-review.csv','.json')) for p in root.rglob('*-review.csv'))
        print(json.dumps({str(p.relative_to(root)):evaluate(p) for p in names},indent=2))
