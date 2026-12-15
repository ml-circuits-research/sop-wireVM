"""Count associations between speaker vocabulary and observed reactions. No language model labels."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,json,re,hashlib,os,io
from pathlib import Path
from emotions import comments,DATA,WORD
from examples import exclude,norm

ROOT=Path(__file__).parent
WORK=Path(os.getenv('E57_WORK','../external-data/wirevm/e57'))
LABELS={a:r['class'] for r in csv.DictReader((ROOT/'labels.csv').open()) for a in r['families'].split()}
LITERAL=re.compile(r'(?:modifier|verb|head|dependent)="([A-Za-z]+)"')


def count(i):
    blocked=exclude()
    words=defaultdict(Counter)
    total=Counter()
    for mod,uid,n,a,t,prev,target,circuits in csv.reader(gzip.open(WORK.parent/'e51'/f'scale-soda-{i:04}.csv.gz','rt')):
        if norm(t) in blocked:
            continue
        sop=json.loads(circuits)[-1]
        if 'form=declarative' not in sop or 'negation=' in sop:
            continue
        label=LABELS.get(a,'other')
        total[label]+=1
        for v in set(LITERAL.findall(sop.lower())):
            if len(v)>=3:
                words[v][label]+=1
    return words,total


def run():
    WORK.mkdir(parents=True,exist_ok=True)
    pins=json.loads((ROOT.parent/'e48_reasoning/goemotions.json').read_text())
    for filename,digest in pins.items():
        assert hashlib.sha256((DATA/filename).read_bytes()).hexdigest()==digest
    refs=defaultdict(Counter)
    counts=Counter()
    for uid,text,sign in comments('train'):
        if sign not in ('positive','negative'):
            sign='other'
        counts[sign]+=1
        for v in set(WORD.findall(text.lower())):
            if len(v)>=3 and v.isalpha():
                refs[v][sign]+=1
    soda=defaultdict(Counter)
    totals=Counter()
    with ProcessPoolExecutor(10) as pool:
        for words,n in pool.map(count,range(120)):
            totals.update(n)
            for word,c in words.items():
                soda[word].update(c)
    fields=['positive','negative','other']
    rows=[[word,*[t[word][k] for t in (refs,soda) for k in fields]]
          for word in sorted(set(refs)|set(soda)) if sum(refs[word].values())+sum(soda[word].values())>=5]
    report=dict(go=counts,soda=totals,distinct=len(rows))
    (ROOT/'counts.json').write_text(json.dumps(report,indent=2)+'\n')
    with gzip.open(WORK/'counts.csv.gz','wt') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['word',*['go_'+k for k in fields],*['soda_'+k for k in fields]])
        w.writerows(rows)
    print(report,flush=True)


if __name__=='__main__':
    run()
