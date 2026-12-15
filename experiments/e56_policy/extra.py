"""Match genuine SODA questions to available persona facts. Keep IDs, labels and executed traces."""
import csv,gzip,re
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus
import examples as e

PATTERNS=list(csv.DictReader((e.ROOT/'requests.csv').open()))


def match(t):
    if not t.endswith('?') or len(t)>56:
        return
    words=set(re.findall('[a-z]+',t.lower()))
    hits={r['field'] for r in PATTERNS if set(r['required'].split())<=words and
          (not r['alternative'] or words&set(r['alternative'].split()))}
    if len(hits)==1:
        return 'self-'+hits.pop()


def collect(i):
    out=[]
    mod=f'scale-soda-{i:04}'
    seen=set()
    for uid,split,ts in corpus.load(mod):
        if split!='train':
            continue
        for n,t in enumerate(ts):
            if len(t['texts'])!=1 or not t['circuits'][0]:
                continue
            a=match(t['text'])
            if a and t['text'] not in seen:
                seen.add(t['text'])
                out.append([mod,uid,n,a,t['text'],ts[n-1]['texts'][-1] if n else '','',e.json.dumps(t['circuits'])])
    return out


def run():
    seen=e.exclude()
    extra=[]
    with ProcessPoolExecutor(10) as pool:
        for batch in pool.map(collect,range(120)):
            for row in batch:
                k=e.norm(row[4])
                if k not in seen:
                    seen.add(k)
                    extra.append(row)
    e.setup()
    rows=e.batch_run(extra)
    with gzip.open(e.WORK/'persona.csv.gz','wt') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(e.HEADER)
        w.writerows(rows)
    print(Counter(r[3] for r in rows),flush=True)


if __name__=='__main__':
    run()
