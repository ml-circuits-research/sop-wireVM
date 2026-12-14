"""Mine productive turn patterns without defining a phrase inventory."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import csv,json,os,re,sys
from wirevm import corpus
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e16_transfer'))
from mine import base,panels,norm
data=base.parent/'e22'
vocab=json.loads((base.parent/'models/vsa-scale/vocab.json').read_text())
frequency=Counter()
for k,v in vocab.items():frequency[k.casefold()]+=v
words=re.compile(r'[A-Za-z]+')
held=panels()
with (root.parent/'e17_review/holdout.csv').open() as stream:
    held.update(norm(row['user']) for row in csv.DictReader(stream))
def candidates(name,partition='train'):
    for uid,split,ts in corpus.load(name):
        if split!=partition or not all(all(t['circuits']) for t in ts) or len(set(t['role'] for t in ts))!=2:continue
        for i in range(1,len(ts)):
            u,r=ts[i-1:i+1]
            if u['role']==r['role'] or not 4<=len(r['text'].split())<=20 or len(r['circuits'])>2:continue
            if not 3<=len(u['text'].split())<=30:continue
            tokens=words.findall(r['text'])
            source=set(words.findall(u['text']))
            common={w for w in tokens if len(w)>2 and frequency[w.casefold()]<10000 and w in source}
            if not common or norm(u['text']) in held:continue
            if i>=3 and ts[i-3]['role']==u['role'] and ts[i-2]['role']==r['role'] and norm(ts[i-3]['text']) not in held:
                part=ts[i-3:i+1]
            else:part=ts[i-1:i+1]
            if sum(s.count('\n')+2 for t in part[:-1] for s in t['circuits'])+2*len(part)-1>88:part=part[-2:]
            key=' '.join('*' if w in common else w.casefold() for w in tokens)
            yield uid,i,key,sorted(common),[dict(t,role=('user','assistant')[j%2]) for j,t in enumerate(part)]
def scan(name):
    target=data/(name+'.jsonl')
    n=0
    with target.with_suffix('.tmp').open('w') as f:
        for row in candidates(name):
            f.write(json.dumps(row,separators=(',',':'))+'\n')
            n+=1
    target.with_suffix('.tmp').replace(target)
    print(name,n,flush=True)
    return n
names=[f'scale-soda-{i:04d}' for i in range(145)]
if __name__=='__main__':
    data.mkdir(exist_ok=True)
    with ProcessPoolExecutor(8) as pool:
        stats=dict(zip(names,pool.map(scan,names),strict=True))
    (data/'counts.json').write_text(json.dumps(stats))
