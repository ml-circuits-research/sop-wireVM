"""Unseen SODA trajectories. Keep texts and cached readings outside both repositories."""
from collections import Counter
from pathlib import Path
import hashlib,json,os,sys,random,re,csv
from wirevm import corpus
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e25'
work.mkdir(exist_ok=True)
def norm(x):return ' '.join(re.findall('[a-z0-9]+',x.lower()))
def positions(t):return sum(c.count('\n')+2 for c in t['circuits'])+2
def source(i):
    for uid,split,ts in corpus.load(f'scale-soda-{i:04d}'):
        if split!='test' or len(ts)<6 or not all(all(t['circuits']) for t in ts[:6]):continue
        if ts[0]['role']==ts[1]['role'] or any(t['role']!=ts[j%2]['role'] for j,t in enumerate(ts[:6])):continue
        if sum(map(positions,ts[:3]))>84 or any(positions(t)>45 for t in ts[:6]):continue
        if any(len(t['circuits'])>4 for t in ts[:6]):continue
        yield uid,[dict(t,role=('user','assistant')[j%2]) for j,t in enumerate(ts[:6])]
def make():
    seen=set()
    pool=[]
    rng=random.Random(909)
    for i in range(143,75,-1):
        rows=list(source(i))
        rng.shuffle(rows)
        for uid,ts in rows[:160]:
            key=tuple(norm(t['text']) for t in ts[:4])
            if key in seen or len(key[3].split())<3:continue
            seen.add(key)
            pool.append((i,uid,ts))
        if len(pool)>=4096:break
    assert len(pool)>=4096,len(pool)
    rng.shuffle(pool)
    pool=pool[:4096]
    text=json.dumps(pool,separators=(',',':'))
    path=work/'soda.json'
    path.write_text(text)
    manifest=dict(sha256=hashlib.sha256(text.encode()).hexdigest(),cal=1024,test=3072,free_sessions=512,
                  shards=dict(Counter(i for i,_,_ in pool)),wires=sum(positions(t)-2-len(t['circuits']) for _,_,ts in pool for t in ts))
    (root/'panel.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(manifest,flush=True)
def soda():
    text=(work/'soda.json').read_text()
    assert hashlib.sha256(text.encode()).hexdigest()==json.loads((root/'panel.json').read_text())['sha256']
    return json.loads(text)
def sessions():
    out=[]
    for _,uid,ts in soda()[1024:1536]:out.append(('soda',uid,ts[::2]))
    for name in ('paired-recall','paired-polarity'):
        for uid,s,ts in corpus.load(name):
            if s=='test':out.append((name,uid,ts[::2]))
    sys.path.insert(0,str(root.parent/'e17_review'))
    from panels import panels,inputs
    for p in panels:
        for r in inputs(p):
            if r['turn']=='1':out.append(('social',p+'/'+r['session'],[]))
            out[-1][2].append(dict(role='user',text=r['user'],texts=[r['user']],circuits=r['input'],group=r['group']))
    return out
if __name__=='__main__':make()
