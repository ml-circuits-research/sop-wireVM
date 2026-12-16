"""Inspect recurrent SODA reactions introducing a second-person proposition. No generated labels."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip,csv,re,json,sys
from mine_topics import corpus,STORE,HERE
PIVOT = re.compile(r"(?<![a-z])you(?= |'re |'ve |'ll |'d )",re.I)
TOKENS = re.compile("[a-z]+",re.I)


def collect(i):
    count = Counter()
    with gzip.open(STORE/f'clauses-{i:04}.csv.gz','wt') as f:
        out = csv.writer(f,lineterminator='\n')
        for uid,_,turns in corpus.load(f'scale-soda-{i:04}'):
            for j,(t,r) in enumerate(zip(turns,turns[1:])):
                if t['role']==r['role']:
                    continue
                for k,(s,g) in enumerate(zip(r['texts'],r['circuits'])):
                    if not g or '?' in s or 'form=interrogative' in g:
                        continue
                    pos = PIVOT.search(s)
                    if not pos or not 3<=pos.start()<=38:
                        continue
                    prefix = s[:pos.start()].strip()
                    if not re.fullmatch(r"[a-zA-Z' ]+",prefix):
                        continue
                    sub = s[pos.start():].lower()
                    if len(TOKENS.findall(sub))<3:
                        continue
                    shared = {w for w in TOKENS.findall(sub) if len(w)>=4}&set(TOKENS.findall(t['text'].lower()))
                    count[prefix]+=1
                    out.writerow([uid,j,k,prefix,' '.join(sorted(shared))])
    return i,sum(count.values())


def aggregate(a,b):
    total = Counter()
    linked = Counter()
    for i in range(a,b):
        with gzip.open(STORE/f'clauses-{i:04}.csv.gz','rt') as f:
            for uid,j,k,prefix,share in csv.reader(f):
                total[prefix]+=1
                if share:
                    linked[prefix]+=1
    with (STORE/f'prefix-{a}-{b}.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerows([p,n,total[p]] for p,n in linked.most_common())


if __name__=='__main__':
    a,b = map(int,sys.argv[1:3])
    with ProcessPoolExecutor(14) as pool:
        for i,n in pool.map(collect,range(a,b)):
            print(i,n,flush=True)
    aggregate(a,b)
