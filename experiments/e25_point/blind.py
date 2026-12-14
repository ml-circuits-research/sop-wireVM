"""Shuffle identities per input. Repeated candidates receive the same judgement."""
import csv,json,random,hashlib,sys
from collections import Counter
from panel import root,work,soda
tags=['e18','wire-mix-9492','point-mix-9492','point12-mix-9492',
      'pointbind-mix-9492','pointwarm-3670','pointattention-3670','pointrebind-8','point-mix-9492-recent']
def panel():
    # First replies all share exactly the same context.
    indexed={}
    for tag in tags:
        rows=json.loads((work/(tag+'-free.json')).read_text())
        indexed[tag]={uid:answers[0]['text'] for d,uid,answers in rows if d=='soda'}
    rng=random.Random(7713)
    cases=rng.sample(soda()[1024:1536],30)
    for j,(_,key,ts) in enumerate(cases,1):
        groups={}
        for t in tags:groups.setdefault(indexed[t][key],[]).append(t)
        values=list(groups)
        rng.shuffle(values)
        yield j,ts[0]['text'],[(s,groups[s]) for s in values]

def run(mode):
    path=root/'ratings.csv'
    if mode=='show':
        with (work/'blind.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['case','user','candidate','response','rating'])
            for j,u,items in panel():
                print(j,u)
                for k,(s,_) in enumerate(items):
                    print(chr(65+k),s or '[empty]')
                    w.writerow([j,u,chr(65+k),s,''])
        return
    with path.open() as f:ratings={int(row['case']):row['grades'] for row in csv.DictReader(f)}
    assert set(ratings)==set(range(1,31))
    counts={t:Counter() for t in tags}
    for j,u,items in panel():
        for (s,models),grade in zip(items,ratings[j],strict=True):
            assert grade in 'NGO' and (s or grade=='O')
            for tag in models:counts[tag][grade]+=1
    print(counts)
    (root/'blind.json').write_text(json.dumps(counts,indent=2)+'\n')
if __name__=='__main__':run(sys.argv[1])
