"""Measure response forms followed by a concrete addition from the original speaker."""
from pathlib import Path
import os,json,gzip,csv,re,hashlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus
from examples import norm,exclude

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E67_WORK','../external-data/wirevm/e67'))
CONTENT=re.compile(r'\b(head|verb|modifier)="([A-Za-z-]+)"')
OPEN=re.compile(r'^(?:What|Which|How|Where|When|Who|Why|Have|Did|Is|Do|Are|Would|Will|Can|Could|Has|Was)\b')
TRIGGER=re.compile(r'\b(head|verb|modifier|dependent|discourse)="([A-Za-z-]+)"')


def material(gs):
    return {v.lower() for g in gs if g for k,v in CONTENT.findall(g) if len(v)>3}


def candidates(x,y):
    if not all(x['circuits']) or '?' in x['text'] or not 'form=declarative' in x['circuits'][-1]:
        return
    for j,(q,h) in enumerate(zip(y['texts'],y['circuits'])):
        if h and q.endswith('?') and 'form=interrogative' in h and OPEN.match(q) and len(q)<81:
            return j,q,h


def scan(i):
    mod=f'scale-soda-{i:04}'
    blocked=exclude()
    counts=Counter()
    qfreq=Counter()
    with gzip.open(WORK/f'{mod}.csv.gz','wt') as f:
        w=csv.writer(f,lineterminator='\n')
        for uid,split,ts in corpus.load(mod):
            if split!='train':
                continue
            for j,(x,y,z) in enumerate(zip(ts,ts[1:],ts[2:])):
                if x['role']==y['role'] or x['role']!=z['role']:
                    continue
                counts['triples']+=1
                item=candidates(x,y)
                if not item or norm(x['text']) in blocked:
                    continue
                n,q,h=item
                counts['questions']+=1
                complete=all(z['circuits'])
                previous=material(x['circuits']+y['circuits'])
                new=material(z['circuits'])-previous if complete else set()
                statement=complete and '?' not in z['texts'][0] and 'form=declarative' in z['circuits'][0]
                detail=statement and bool(new)
                counts['new_material']+=bool(new)
                counts['statement_with_material']+=detail
                counts['single_question']+=len(y['texts'])==1
                counts['only_question_then_detail']+=detail and len(y['texts'])==1
                qfreq[q]+=1
                w.writerow([uid,j,n,int(detail),int(len(y['texts'])==1),q,h.replace('\n',' '),
                            x['circuits'][-1].replace('\n',' '),norm(x['text']),len(new)])
    return counts,qfreq


if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    counts=Counter()
    forms=Counter()
    with ProcessPoolExecutor(10) as pool:
        for i,(c,f) in enumerate(pool.map(scan,range(120))):
            counts.update(c)
            forms.update(f)
            if i%20==19:
                print(i+1,counts,flush=True)
    counts['unique_questions']=len(forms)
    counts['frequency_30']=sum(n>=30 for n in forms.values())
    (ROOT/'survey.json').write_text(json.dumps(counts,indent=2)+'\n')
    with (WORK/'forms.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows(forms.most_common())
