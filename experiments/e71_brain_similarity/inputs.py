"""Construct immutable reader inputs. The construction list contains no test rows."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from bootstrap import published
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import dialogue,session
from encode import clinc, sources
from experiments.e45_meaning.panel import panel as traps

WORK = Path(os.environ.get('E71','../external-data/wirevm/e71'))
ROOT = Path(__file__).resolve().parent
TRAIN = '085636d8e62f4daf546d3e34f72898fe2d2aa1674fe48ab4bcc3ba6e1bfc7c50'


def construction():
    claims, queries = {}, {}
    for row in published('dialogue-memory-e38-v2',TRAIN):
        graph = parse(multiline(row['syntax']))
        header = dialogue.turn(graph,0,'user')[0]
        query = session.request(graph,header)
        fact = session.claim(graph,header)
        if query:
            queries[row['prompt']] = query
        if fact and fact['positive']:
            claims[row['prompt']] = (fact['owner'],fact['field'])
    return claims, queries


def speed_prompts():
    return [(t,c) for _,t,_,c in clinc('train') if c][:1000]


def read(job):
    name, texts = job
    tmp = WORK/(name+'.tmp')
    with tmp.open('wb') as f:
        subprocess.run(['node',ROOT/'read.mjs'],input=json.dumps(texts).encode(),stdout=f,check=True)
    assert sum(1 for _ in tmp.open())==len(texts)
    tmp.replace(WORK/(name+'.jsonl'))
    print('ready',name,len(texts),flush=True)


if __name__=='__main__':
    jobs = []
    for name in sys.argv[1:]:
        if name=='speed':
            texts = [t for t,_ in speed_prompts()]
            jobs.append((name,texts[:32]+texts))
        elif name=='train':
            c,q = construction()
            jobs.append((name,sorted(c.keys()|q.keys())))
        else:
            texts = sorted({s for _,_,p in traps() for k,s in p.items() if k!='short'}) if name=='trap' else sources(name)
            n = {'memory':1,'intent':4,'event':14,'trap':1}[name]
            print(name,len(texts),flush=True)
            for i in range(n):
                jobs.append((name+str(i),texts[i::n]))
    with ThreadPoolExecutor(14) as pool:
        list(pool.map(read,jobs))
