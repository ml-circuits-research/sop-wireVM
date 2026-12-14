"""Rebalance assistant practice using intact turns from the existing formalized sources."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import csv,json,random,sys
from pathlib import Path
from wirevm import assistant as a,corpus,reading,point_cache
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e16_transfer'))
from mine import base,panels,norm
cache=base.parent/'e20'
knowledge=['instruct-advice','instruct-questions','everyday-spacy-v1','smoltalk-spacy-v1']
def blocked():
    with (root.parent/'e17_review/holdout.csv').open() as f:
        return panels()|{norm(row['user']) for row in csv.DictReader(f)}
def size(t):return sum(1+s.count('\n') for s in t['circuits'])
def positions(t):return size(t)+len(t['circuits'])+2
def options(name,vocab):
    held=blocked()
    broad=name in knowledge
    for uid,split,ts in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in ts):continue
        if broad and any(t['role'] not in ('user','assistant') for t in ts):continue
        if len(set(t['role'] for t in ts))!=2:continue
        for i in range(1,len(ts)):
            if broad and ts[i]['role']!='assistant':continue
            q,r=ts[i-1:i+1]
            if positions(r)>72 or len(r['circuits'])>4:continue
            short=i>=3 and len(q['text'].split())<=4
            if not broad:
                if len(r['circuits'])>2 or size(r)>20:continue
                # In addition to short follow-ups, sample turns sharing less frequent words.
                if not short and not any(vocab.get(w,0)<1500 for w in set(norm(q['text']).split())&set(norm(r['text']).split())):continue
            part=ts[i-3:i+1] if i>=3 else ts[i-1:i+1]
            if sum(map(positions,part[:-1]))+1>88:continue
            if any(x['role']==y['role'] for x,y in zip(part,part[1:])):continue
            if any(norm(t['text']) in held for t in part[::2]):continue
            yield uid,i,('qa' if broad else 'short' if short else 'shared'),[dict(t,role=('user','assistant')[j%2]) for j,t in enumerate(part)]
def encode(codec,ts):
    offset=sum(map(positions,ts[:-1]))+1
    (sample,)=codec.chunks(ts,score_from=offset)
    x,labels=sample
    assert len(x)==sum(map(positions,ts))-1 and labels[0][0]==offset-1
    assert len(labels)==positions(ts[-1])-1 and labels[-1][1]==[codec.ids[a.TURN]]
    if any(codec.ids[a.UNKNOWN] in ids for _,ids,_ in labels):return None
    return sample
def build(name):
    vocab=json.loads((base.parent/'models/vsa-scale/vocab.json').read_text())
    codec=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    rng=random.Random(name+'-20')
    pool=list(options(name,vocab))
    rng.shuffle(pool)
    counts=Counter()
    used=set()
    replies=set()
    h=sha256()
    target=cache/(name+'.vsa')
    with target.with_suffix('.tmp').open('wb') as f:
        group=[]
        for uid,i,kind,ts in pool:
            answer=norm(ts[-1]['text'])
            if uid in used or answer in replies or (kind!='qa' and counts[kind]>=512):continue
            sample=encode(codec,ts)
            if sample is None:
                counts['unrepresentable']+=1
                continue
            group.append(sample)
            used.add(uid)
            replies.add(answer)
            h.update(f'{uid}/{i}\n'.encode())
            counts[kind]+=1
            counts.update(items=1,wires=sum(map(size,ts)),target_wires=size(ts[-1]),circuits=len(ts[-1]['circuits']),multi=int(len(ts)>2))
            if len(group)==256:
                f.write(point_cache.pack(group))
                group=[]
            if counts['short']==counts['shared']==512:break
        if group:f.write(point_cache.pack(group))
    target.with_suffix('.tmp').replace(target)
    result=dict(**point_cache.key(name,reading.declared_schema(),vocab),sha256=point_cache.checksum(target),ids=h.hexdigest(),counts=dict(counts))
    print(name,counts['items'],counts['multi'],counts['target_wires'],flush=True)
    target.with_suffix('.json').write_text(json.dumps(result))
    return result
if __name__=='__main__':
    assert a.DEVICE=='cpu'
    cache.mkdir(exist_ok=True)
    names=knowledge+[f'scale-soda-{i:04d}' for i in range(144,-1,-1)]
    with ProcessPoolExecutor(6) as p:
        results=dict(zip(names,p.map(build,names),strict=True))
    (root/'sources.json').write_text(json.dumps(results,indent=2)+'\n')
