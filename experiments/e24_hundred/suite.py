"""Frozen E24 tasks, trained together. Never feed a task id to the model."""
from pathlib import Path
from collections import Counter
import json,csv,sys,os,hashlib
from wirevm import corpus,sop,reading
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e24'
work.mkdir(exist_ok=True)
def catalogue():
    with (root/'tasks.csv').open() as f:return list(csv.DictReader(f))
def dataset():
    tasks=catalogue()
    assert len(tasks)==100
    counts=Counter()
    seen=set()
    for d in dict.fromkeys(t['domain'] for t in tasks):
        for uid,split,ts in corpus.load('skills-'+d+'-v1'):
            i,s,n=uid.split('-')
            assert tasks[int(i)-1]['domain']==d and s==split
            assert len(ts)==2 and ts[0]['text'] not in seen
            seen.add(ts[0]['text'])
            counts[int(i),s]+=1
            yield int(i),split,int(n),ts
    assert counts==Counter({(i,s):n for i in range(1,101) for s,n in [('train',64),('cal',4),('test',8)]})
def terms(turn):
    return [v for c in turn['circuits'] for w in sop.parse(c) for _,v in w.strings()]
def prepare():
    rows=list(dataset())
    values=Counter()
    for i,s,n,ts in rows:
        values[s+'_wires']+=sum(c.count('\n')+1 for t in ts for c in t['circuits'])
        values[s+'_target']+=sum(c.count('\n')+1 for c in ts[-1]['circuits'])
        values[s]+=1
    chosen=[(i,s,n,u,r) for i,s,n,(u,r) in rows if s!='train' or n<4]
    gold=[dict(i=i,split=s,index=n,user=u['text'],answer=r['text'],circuits=r['circuits']) for i,s,n,u,r in chosen]
    (work/'gold.json').write_text(json.dumps(gold))
    values['digest']=hashlib.sha256((work/'gold.json').read_bytes()).hexdigest()
    print(values,flush=True)
    (root/'volume.json').write_text(json.dumps(values,indent=2)+'\n')
    for reader in ('spacy','rvss'):
        if reader=='rvss':
            os.environ['WIREVM_READER']='rvss'
            text=sorted({v for i,s,n,u,r in chosen for v in u['texts']})
            parsed=dict(zip(text,reading.read(text,jobs=3),strict=True))
            assert all(parsed.values())
        prompts=[dict(turn='1',input=(u['circuits'] if reader=='spacy' else [parsed[s] for s in u['texts']])) for *_,u,r in chosen]
        (work/(reader+'-inputs.json')).write_text(json.dumps(prompts))
if __name__=='__main__':prepare()
