"""Frequency and shape mining on the frozen SODA training modules only."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json,os,re,time
from pathlib import Path
from wirevm import corpus

base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e38'
root=Path(__file__).parent
literal=re.compile(r'"(?:[^"\\]|\\.)*"|[@$][\w.-]+')

def shape(sop):
    ids={}
    def slot(m):
        s=m[0]
        if s[0]=='"':
            return '*'
        return s[0]+str(ids.setdefault(s[1:],len(ids)))
    return literal.sub(slot,sop)

def scan(i):
    words,stats=Counter(),Counter()
    for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
        if split!='train':
            continue
        stats['sessions']+=1
        for t in ts[1:]:
            stats['replies']+=1
            for text,circuit in zip(t['texts'],t['circuits']):
                stats['sentences']+=1
                if not circuit:
                    stats['unread']+=1
                elif len(text)<=96:
                    words[text]+=1
    return stats,words.most_common(3000)

if __name__=='__main__':
    start=time.monotonic()
    words,stats=Counter(),Counter()
    with ProcessPoolExecutor(8) as pool:
        for n,(s,w) in enumerate(pool.map(scan,range(120)),1):
            stats.update(s)
            words.update(dict(w))
            if n%10==0: print(n,stats,flush=True)
    (base/'frequent.json').write_text(json.dumps(words.most_common(5000)))
    print(round(time.monotonic()-start,2),words.most_common(15))
    (root/'mine.json').write_text(json.dumps(dict(modules=[0,119],counts=stats,limit_per_module=3000),indent=2)+'\n')
