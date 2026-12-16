"""Select by source identity alone. Only first-speaker turns enter the evaluation cache."""
import csv,gzip,hashlib,heapq,json,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus

ROOT=Path(__file__).parent
WORK=Path(os.getenv('E58_WORK','../external-data/wirevm/e58'))


def module(i):
    def stream():
        for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
            key=hashlib.sha256(f'e58/{i}/{uid}'.encode()).hexdigest()
            yield key,uid,[t for t in ts if t['role']==ts[0]['role']]
    return heapq.nsmallest(20,stream())


def run():
    WORK.mkdir(parents=True,exist_ok=True)
    with (ROOT/'panel.csv').open('w') as f,gzip.open(WORK/'sources.jsonl.gz','wt') as out,ProcessPoolExecutor(9) as p:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['module','uid','user_turns','sha256'])
        for i,items in enumerate(p.map(module,range(120,145)),120):
            for _,uid,ts in items:
                raw=json.dumps(ts,sort_keys=True)
                w.writerow([i,uid,len(ts),hashlib.sha256(raw.encode()).hexdigest()])
                out.write(raw+'\n')


if __name__=='__main__':
    run()
