"""Collect interrogative forms by the whole normalized SOP graph, retaining counts and source IDs."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,hashlib,json,re
from pathlib import Path
from wirevm import corpus
from experiments.e38_dialogue.mine import shape

ROOT=Path(__file__).parent
WORK=Path('../external-data/wirevm/e52')
WH=re.compile(r'^(where|when|why|how|what)\b',re.I)
def mine(i):
    candidates=Counter()
    examples={}
    for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
        if split!='train':
            continue
        for n,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role'] or not x['circuits'][-1] or 'form=declarative' not in x['circuits'][-1]:
                continue
            for j,(t,c) in enumerate(zip(y['texts'],y['circuits'])):
                match=WH.match(t)
                if not match or not c or not t.endswith('?') or len(t)>64:
                    continue
                key=match[1].lower(),shape(c),t
                candidates[key]+=1
                examples.setdefault(key,(i,uid,n,j))
    return [(key,count,examples[key]) for key,count in candidates.items() if count>1]


def run():
    all_rows=Counter()
    samples={}
    with ProcessPoolExecutor(10) as pool:
        for batch in pool.map(mine,range(120)):
            for key,count,example in batch:
                all_rows[key]+=count
                samples.setdefault(key,example)
    with (WORK/'question-forms.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['word','shape','text','count','module','uid','turn','sentence'])
        for (wh,s,t),count in all_rows.most_common():
            w.writerow([wh,s.replace('\n',' '),t,count,*samples[wh,s,t]])
    for wh in ('where','when','why','how','what'):
        print(wh,[(t,count) for (k,s,t),count in all_rows.most_common() if k==wh][:14],flush=True)


if __name__=='__main__':
    run()
