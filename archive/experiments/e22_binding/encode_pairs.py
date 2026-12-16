"""Matched wireVSS training examples. Change only the action at a shared literal."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json,random,sys
from harvest import root,data,vocab,names,candidates,norm
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import encode,positions,size,a,reading,point_cache
from wirevm.sop import parse

def literals(t):
    return {v for c in t['circuits'] for w in parse(c) for _,v in w.strings()}

def valid(ts,common):
    u,r=ts[-2:]
    if sum(map(positions,ts[:-1]))+1>88 or positions(r)>72:return set()
    shared=literals(u)&literals(r)&set(common)
    # Avoid introducing a previously absent capitalized name as the bot's own identity.
    if any(w.istitle() and len(w)>1 for s in r['texts'] for w in s.split()[1:] if w not in u['text']):return set()
    return shared

def encode_one(codec,ts,shared):
    old=codec.prefer_copy
    try:
        codec.prefer_copy=lambda w: w in shared or old(w)
        new=encode(codec,ts)
    finally:codec.prefer_copy=old
    if new is None:return
    x,labels=new
    # Recover the literal for each pointer from the exact supervised prefix.
    rows=list(codec.rows(ts[:-1]))
    baseline=[]
    n=m=0
    for i,actions,sources in labels:
        ids=actions.copy()
        src=sources.copy()
        for j,s in enumerate(sources):
            if s<0:continue
            kind,k=codec.symbols[ids[j]]
            assert kind=='copy' and s<=i
            literal=rows[s][1][k]
            n+=1
            if not old(literal):
                assert literal in shared
                ids[j]=codec.ids[a.STR,literal]
                src[j]=-1
                m+=1
        baseline.append((i,ids,src))
    if not n:return
    return (x,baseline),new,n,m

def work(task):
    index,block=task
    codec=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    counts=Counter()
    retained=[]
    original=[]
    binding=[]
    for uid,i,key,values,ts in block:
        shared=valid(ts,values)
        if not shared:continue
        pair=encode_one(codec,ts,shared)
        if not pair:continue
        first,second,n,m=pair
        if len(retained)%50==0:
            exact=encode(codec,ts)
            assert exact[1]==first[1] and (exact[0]==first[0]).all()
        original.append(first)
        binding.append(second)
        retained.append((uid,i,key,values,norm(ts[-1]['text'])))
        counts.update(items=1,multi=int(len(ts)>2),copies=n,changed=m,changed_rows=int(m>0),
                      wires=sum(map(size,ts)),target_wires=size(ts[-1]))
    hashes={}
    for tag,rows in [('ordinary',original),('binding',binding)]:
        path=data/f'{tag}-{index}.vsa'
        payload=point_cache.pack(rows)
        path.write_bytes(payload)
        hashes[tag]=sha256(payload).hexdigest()
    return counts,retained,hashes

def run():
    assert a.DEVICE=='cpu'
    path=data/'chosen.jsonl'
    assert point_cache.checksum(path)==json.loads((root/'selection.json').read_text())['sha256']
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    random.Random(191).shuffle(rows)
    stats=Counter()
    outputs=[]
    chunks=[]
    with ProcessPoolExecutor(5) as pool:
        for counts,records,hashes in pool.map(work,enumerate(rows[i:i+256] for i in range(0,len(rows),256))):
            stats.update(counts)
            outputs.extend(records)
            chunks.append(hashes)
    result=dict(stats=stats,groups=len(set(x[2] for x in outputs)),responses=len(set(x[-1] for x in outputs)),
                digest=sha256(json.dumps(outputs).encode()).hexdigest(),chunks=chunks)
    (data/'ids.json').write_text(json.dumps(outputs))
    (root/'pairs.json').write_text(json.dumps(result,indent=2)+'\n')
    print(stats,flush=True)
if __name__=='__main__':run()
