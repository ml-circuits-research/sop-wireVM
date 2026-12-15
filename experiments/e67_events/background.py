"""Count each eligible context once for every retained key, including replies without a question."""
import gzip,csv,json
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from wirevm import parse,corpus
from wirevm.tools import event_questions as eq
from triples import ROOT,WORK,norm,exclude


def scan(i):
    counts=Counter()
    c=Counter()
    blocked=exclude()
    with gzip.open(WORK/f'contexts-{i:04}.csv.gz','wt') as f:
        w=csv.writer(f,lineterminator='\n')
        for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
            if split!='train':
                continue
            for j,(x,y,z) in enumerate(zip(ts,ts[1:],ts[2:])):
                if x['role']==y['role'] or x['role']!=z['role'] or '?' in x['text'] or not all(x['circuits']):
                    continue
                g=x['circuits'][-1]
                if 'form=declarative' not in g:
                    continue
                c['declarative']+=1
                ev=eq.event(parse(g))
                if not ev:
                    continue
                c['event']+=1
                selected=[k for k in ev['features'] if k in features]
                if not selected:
                    continue
                text=norm(x['text'])
                if text in blocked:
                    continue
                c['matched_key']+=1
                counts.update(selected)
                w.writerow([uid,j,text,*selected])
    return counts,c


if __name__=='__main__':
    with (WORK/'associations.csv').open() as f:
        features={k for _,k,q in csv.reader(f)}
    counts=Counter()
    totals=Counter()
    with ProcessPoolExecutor(10) as pool:
        for i,(c,t) in enumerate(pool.map(scan,range(120))):
            counts.update(c)
            totals.update(t)
            if i%20==19:
                print(i+1,totals,flush=True)
    (WORK/'background.json').write_text(json.dumps(counts,sort_keys=True)+'\n')
    (ROOT/'background.json').write_text(json.dumps(totals,indent=2)+'\n')
