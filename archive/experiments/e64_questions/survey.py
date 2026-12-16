"""Count recurring follow-ups directly after assertions. Training data only."""
import os,csv,json,gzip,re
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter,defaultdict
from wirevm import corpus
from examples import norm,exclude

WORK=Path(os.getenv('E64_WORK','../external-data/wirevm/e64'))
ROOT=Path(__file__).parent
HEAD=re.compile(r'head="([a-zA-Z]+)"')
VERB=re.compile(r'\bverb="([a-zA-Z]+)"')
WH=re.compile(r'^(How|Where|When|What|Why|Who|Which|Have|Did|Do|Are|Can|Would|Is|Will)\b')


def scan(i):
    blocked=exclude()
    c=Counter()
    mod=f'scale-soda-{i:04}'
    qforms=Counter()
    pairs=Counter()
    with gzip.open(WORK/(mod+'.csv.gz'),'wt') as f:
        out=csv.writer(f,lineterminator='\n')
        for uid,split,ts in corpus.load(mod):
            if split!='train':
                continue
            for j,(x,y) in enumerate(zip(ts,ts[1:])):
                if x['role']==y['role']:
                    continue
                c['pairs']+=1
                t=x['texts'][-1]
                g=x['circuits'][-1]
                if not g or 'form=declarative' not in g or 'form=interrogative' in g or '?' in t:
                    continue
                c['statements']+=1
                if '?' not in y['text']:
                    continue
                c['question']+=1
                if norm(x['text']) in blocked:
                    continue
                for n,(q,h) in enumerate(zip(y['texts'],y['circuits'])):
                    if not h or not q.endswith('?') or len(q)>78 or not WH.match(q) or 'form=interrogative' not in h:
                        continue
                    c['form']+=1
                    verbs=VERB.findall(g.lower())
                    heads=set(HEAD.findall(g.lower()))
                    repeat=sorted(word for word in heads.intersection(HEAD.findall(h.lower())) if len(word)>=4)
                    qforms[q]+=1
                    if len(verbs)==1:
                        pairs[verbs[0],q]+=1
                    c['shared']+=bool(repeat)
                    out.writerow([uid,j,n,t,g.replace('\n',' '),q,h.replace('\n',' '),' '.join(repeat)])
                    break
    return c,qforms.most_common(2500),pairs.most_common(2000)


if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    totals=Counter()
    forms=Counter()
    pairs=Counter()
    with ProcessPoolExecutor(10) as pool:
        for i,(counts,qs,pq) in enumerate(pool.map(scan,range(120))):
            totals.update(counts)
            forms.update(dict(qs))
            pairs.update(dict(pq))
            if i%20==19:
                print(i+1,totals,flush=True)
    (ROOT/'training.json').write_text(json.dumps(totals,indent=2)+'\n')
    for name,items in [('forms',forms),('pairs',pairs)]:
        with (WORK/(name+'.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            for k,v in items.most_common():
                w.writerow([v,*(k if isinstance(k,tuple) else (k,))])
