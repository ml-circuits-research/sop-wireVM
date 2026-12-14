"""Build reusable E16 assistant batches outside Git. Run with CUDA_VISIBLE_DEVICES=''."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,random,sys,torch
from wirevm import assistant as a, corpus,reading
from mine import root,base,panels,norm
sys.path.insert(0,str(root.parent/'e14_pairs'))
from pairs import examples,targets
from context import extend
cache=base/'batches'
social=['paired-social','paired-recall','paired-polarity','social-practice','practice-values','practice-continuity']
def collect(name):
    if name in social:
        yield from corpus.load(name)
        return
    with (base/'selected.jsonl').open() as f:
        for line in f:
            domain,uid,j,u,t=json.loads(line)
            if domain==name:yield uid+'-'+str(j),'train',[u,t]

def prepare(name, *, transform=None, output=cache):
    blocked=panels()
    rng=random.Random(501)
    vocab=json.loads((base.parent/'models/vsa-scale/vocab.json').read_text())
    codec=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    paired=name.startswith('paired-')
    rows=list(collect(name))
    keep=[]
    for i in range(0,len(rows),2 if paired else 1):
        block=rows[i:i+(2 if paired else 1)]
        if paired:assert len(block)==2 and block[0][1]==block[1][1]
        if block[0][1]!='train':continue
        if any(not all(t['circuits']) or (t['role']=='user' and norm(t['text']) in blocked) for _,_,ts in block for t in ts):continue
        keep.extend(block)
    if transform is not None:keep=transform(keep)
    encoded={s[0]:s for s in examples(codec,name,True,keep)}
    assert len(encoded)==len(keep)
    units=[]
    counts=Counter()
    for i in range(0,len(keep),2 if paired else 1):
        unit=[encoded[uid] for uid,_,_ in keep[i:i+(2 if paired else 1)]]
        if any(c['unknown_actions'] or len(samples)!=1 for _,c,samples in unit):
            counts['excluded_encoding']+=len(unit)
            continue
        for _,c,_ in unit:counts.update(c)
        units.append(unit)
    rng.shuffle(units)
    if paired:
        units,stats=extend(codec,units)
        counts.update({k:v for k,v in stats.items() if k!='digest'})
    units.sort(key=lambda group:max(len(ex[2][0][0]) for ex in group))
    size=10 if paired else 20
    digest=sha256()
    groups=[]
    for i in range(0,len(units),size):
        part=[ex for unit in units[i:i+size] for ex in unit]
        for uid,_,_ in part:digest.update((uid+'\n').encode())
        batch=a.pack_batch([ex[2][0] for ex in part],device='cpu')
        groups.append((*batch,*targets(batch,codec)))
    assert sum(len(g[1]) for g in groups)==counts['target_wires']+counts['target_circuits']+counts['turn_ends']
    counts['aligned_turns']=sum(len(g[5]) for g in groups)
    counts['batches']=len(groups)
    target=output/name
    target.mkdir(parents=True,exist_ok=True)
    for i in range(0,len(groups),24):
        path=target/f'{i//24:04d}.pt'
        torch.save(groups[i:i+24],path.with_suffix('.tmp'))
        path.with_suffix('.tmp').replace(path)
    print(name,counts['items'],counts['wires'],flush=True)
    return name,dict(counts,digest=digest.hexdigest())

if __name__=='__main__':
    assert a.DEVICE=='cpu'
    path=base/'selected.jsonl'
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/'selection.json').read_text())['sha256']
    names=[f'scale-soda-{i:04d}' for i in range(32)]+social
    cache.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        sources=dict(pool.map(prepare,names))
    totals={}
    for label,group in [('responses',names[:-6]),('practice',social)]:
        sums=Counter()
        for source in group:sums.update({k:v for k,v in sources[source].items() if k!='digest'})
        totals[label]=dict(sums)
    out=dict(totals=totals,sources=sources)
    tmp=root/'batches.tmp'
    tmp.write_text(json.dumps(out,indent=2)+'\n')
    tmp.replace(root/'batches.json')
    print(totals,flush=True)
