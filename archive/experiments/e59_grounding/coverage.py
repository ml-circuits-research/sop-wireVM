"""Can first-person statements be grounded in a second-person response without inventing content?"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,re,json
from pathlib import Path
from wirevm import corpus
from wirevm.tools.focus import PERSON

ROOT=Path(__file__).parent
WORK=Path('../external-data/wirevm/e59')
WORD=re.compile(r"[a-z]+|'[a-z]+")
HEAD=re.compile(r'\bhead="([a-zA-Z]+)"')


def scan(i):
    counts=Counter()
    mod=f'scale-soda-{i:04}'
    with gzip.open(WORK/(mod+'.csv.gz'),'wt') as f:
        w=csv.writer(f,lineterminator='\n')
        for uid,split,ts in corpus.load(mod):
            if split!='train':
                continue
            for n,(x,y) in enumerate(zip(ts,ts[1:])):
                if x['role']==y['role']:
                    continue
                counts['pairs']+=1
                t=x['texts'][-1]
                g=x['circuits'][-1]
                if not g or not t.startswith(('I ',"I'")) or 'form=declarative' not in g:
                    continue
                counts['first_person']+=1
                tokens=WORD.findall(t.lower())
                if not 3<=len(tokens)<=15 or 'you' in tokens or 'your' in tokens:
                    continue
                counts['eligible_length']+=1
                target=[PERSON.get(k,k).lower() for k in tokens]
                nouns={a.lower() for a in HEAD.findall(g) if len(a)>3}
                exact=embedded=overlap=None
                for r,h in zip(y['texts'],y['circuits']):
                    if not h:
                        continue
                    actual=WORD.findall(r.lower())
                    if actual==target:
                        exact=r
                    if ' '+' '.join(target)+' ' in ' '+' '.join(actual)+' ':
                        embedded=r
                    if 'you' in actual or 'your' in actual:
                        if nouns.intersection(a.lower() for a in HEAD.findall(h)):
                            overlap=r
                counts['literal_reflection']+=bool(exact)
                counts['included_reflection']+=bool(embedded)
                counts['reused_head_second_person']+=bool(overlap)
                if exact or embedded or overlap:
                    w.writerow([i,uid,n,t,exact or '',embedded or '',overlap or '',g.replace('\n',' ')])
    return counts


if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(10) as p:
        counts=sum(p.map(scan,range(120)),Counter())
    print(counts)
    (ROOT/'coverage.json').write_text(json.dumps(counts,indent=2)+'\n')
