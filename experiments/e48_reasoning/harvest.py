"""First-sentence topic follow-ups and full tone responses, retaining SODA coordinates."""
import gzip
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
import re

from emotions import WORK, ROOT
from wirevm import corpus
from wirevm.tools.feeling import SCOPE
from wirevm.converse import open_chat

QUESTION = re.compile(r"(What kind of|What|An|A|The) ([a-z]{3,})\?")

def scan(i):
    counts=Counter()
    with gzip.open(WORK/f'soda{i:03}.jsonl.gz','wt') as out:
        for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
            if split!='train':
                continue
            for n,(x,y) in enumerate(zip(ts,ts[1:])):
                if x['role']==y['role'] or not x['circuits'][-1]:
                    continue
                t=y['texts'][0]
                match=QUESTION.fullmatch(t)
                if match:
                    prefix,word=match.groups()
                    if word in SCOPE['pronouns'] or 'head="'+word+'"' not in x['circuits'][-1]:
                        continue
                    family='follow'
                elif t in labels and labels[t] in {'positive','negative','greeting','leave','thanks'}:
                    family=labels[t]
                else:
                    continue
                counts[family]+=1
                out.write(json.dumps([i,uid,n,x['texts'][-1],x['circuits'][-1],t,family,len(x['texts']),len(y['texts'])])+'\n')
    return counts


def rows(indices):
    for i in indices:
        with gzip.open(WORK/f'soda{i:03}.jsonl.gz','rt') as f:
            yield from map(json.loads,f)


if __name__=='__main__':
    import multiprocessing
    bot=open_chat(strategy='toolVSS')
    labels={t:g for g,t in bot.kb['options']}
    with ProcessPoolExecutor(10,mp_context=multiprocessing.get_context('fork')) as pool:
        counts=list(pool.map(scan,range(145)))
    print(sum(counts[:120],Counter()),sum(counts[120:],Counter()),flush=True)
    questions=sorted({r[5] for r in rows(range(145)) if r[6]=='follow'})
    print(len(questions),flush=True)
    bot.reader.read(questions,jobs=6,chunk=128)
