"""Compare evaluation prompts and complete user histories with actual training inputs."""
import csv
import json
from pathlib import Path
import re
from wirevm import corpus


def key(text):
    return tuple(re.findall(r'[^\W_]+',text.casefold()))


def measure(name, suites):
    prompts, histories = set(),set()
    words = 0
    for _,s,ts in corpus.load(name):
        if s != 'train' or any(not all(t['circuits']) for t in ts):
            continue
        history=[]
        for t in ts:
            words += len(t['text'].split())
            if t['role']=='user':
                history.append(key(t['text']))
                prompts.add(history[-1])
                histories.add(tuple(history))
    rows = dict(words=words)
    for suite, cases in suites.items():
        history, matched, shared = [],[],[]
        for i,row in enumerate(cases,1):
            if row['turn']=='1':
                history=[]
            history.append(key(row['user']))
            if history[-1] in prompts:
                matched.append(i)
            if tuple(history) in histories:
                shared.append(i)
        rows[suite] = dict(prompt=matched, user_history=shared)
    return rows


if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    root=Path(__file__).parent
    suites={}
    for name in ('sessions','transfer','site','follow'):
        with (root/(name+'.csv')).open() as f:
            suites[name]=list(csv.DictReader(f))
    names=sorted(p.name for p in corpus.ROOT.iterdir() if p.name.startswith(('dialogue-','everyday-','instruct-')))
    with ProcessPoolExecutor(4) as pool:
        print(json.dumps(dict(zip(names,pool.map(measure,names,[suites]*len(names)))),indent=2))
