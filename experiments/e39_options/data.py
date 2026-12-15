"""Keep utterance/circuit pairs that actually occurred in SODA. Complete module holdout."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json,os,re
from pathlib import Path
from wirevm import corpus
from spec import phrases
root=Path(__file__).parent
work=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e39'
codes={t:k for k,ts in phrases().items() for t in ts}

def scan(i):
    rows=[]
    for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
        if split!='train':
            continue
        for n,(x,y) in enumerate(zip(ts,ts[1:])):
            if y['text'] not in codes or len(y['texts'])!=1 or not y['circuits'][0]:
                continue
            if len(x['texts'])!=1 or not x['circuits'][0]:
                continue
            history=[c for t in ts[max(n-2,0):n] for c in [t['circuits'][-1]] if c]
            rows.append([i,uid,n,history,x['text'],x['circuits'][0],y['text'],codes[y['text']]])
    return rows

if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=[x for part in pool.map(scan,range(145)) for x in part]
    def key(x):return tuple(re.findall(r'\w+',x[4].casefold()))
    train={key(x) for x in rows if x[0]<120}
    held=[x for x in rows if x[0]>=120 and key(x) not in train]
    keep=[x for x in rows if x[0]<120]+held
    print(len(keep),len(held),Counter(x[-1] for x in held))
    with (work/'pairs.jsonl').open('w') as f:
        for x in keep:
            f.write(json.dumps(x)+'\n')
