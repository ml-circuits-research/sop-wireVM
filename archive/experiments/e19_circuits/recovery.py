"""Measure unbinding and interference independently of next-circuit prediction."""
from collections import Counter,defaultdict
import sys,os,json,time,random,hashlib,gc
from pathlib import Path
import numpy as np
import torch
from wirevm import corpus,reading,vss
from wirevm.fields import Fields
from wirevm.compose import Compose
from wirevm.sop import parse,REF,STR
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e19'
def write(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,indent=2)+'\n')
    tmp.replace(path)
def relative(sop):
    ws=parse(sop)
    index={w.id:i for i,w in enumerate(ws)}
    return [(w.type,tuple((k,kind,index[v]-i if kind==REF else v) for k,kind,v in w.slots)) for i,w in enumerate(ws)]
def sample():
    pool=defaultdict(list)
    seen=set()
    skip=Counter()
    for _,split,turns in corpus.load('soda-spacy-v1'):
        if split!='test' or not all(all(t['circuits']) for t in turns):continue
        for t in turns:
            for sop in t['circuits']:
                row=relative(sop)
                key=tuple(row)
                if key in seen:continue
                seen.add(key)
                n=len(row)
                if n>48 or any(len(v)>32 for _,v in row):
                    skip['over_limit']+=1
                    continue
                group=next(i for i in [3,7,15,24,48] if n<=i)
                pool[group].append(sop)
    rng=random.Random(152)
    for k,vals in sorted(pool.items()):
        rng.shuffle(vals)
        print('pool',k,len(vals),flush=True)
    print('skipped',skip,flush=True)
    work.mkdir(parents=True,exist_ok=True)
    write(work/'pool.json',pool)
    return pool
def measure(ref,dec,available):
    out=Counter(tested=1,wires=len(ref),all_exact=int(dec==ref),decoded=int(bool(dec)),available=int(available),
                available_exact=int(available and dec==ref))
    if not available:return out
    dec=dec or []
    out['length_ok']=int(len(dec)==len(ref))
    for i,(name,row) in enumerate(ref):
        props=dec[i][1] if i<len(dec) and dec[i][0]==name else []
        out['available_wires']+=1
        out['wires_ok']+=int(i<len(dec) and dec[i]==ref[i])
        for j,(k,t,v) in enumerate(row):
            if t==REF:
                kind='back' if v<0 else 'forward'
                out[kind]+=1
                out[kind+'_ok']+=int(j<len(props) and props[j]==row[j])
        for k,n in Counter(x[0] for x in row).items():
            if n<2:continue
            get=lambda xs:[x[1:] for x in xs if x[0]==k]
            out['repeated']+=1
            out['repeated_ok']+=int(get(props)==get(row))
    return out
def run(dim,split):
    torch.set_num_threads(1)
    t0=time.monotonic()
    vocab=json.loads((base/'models/e16/current/vocab.json').read_text())
    enc=Fields('circuitVSS',dim,reading.declared_schema())
    dec=Compose(enc,None,vocab,max_wires=48,max_slots=32,refine=True)
    pool=json.loads((work/'pool.json').read_text())
    report=dict(dim=dim,split=split,literals=len(vocab),lengths={},total=Counter())
    digest=hashlib.sha256()
    for group,items in pool.items():
        c=Counter()
        n=min(96,len(items)//2)
        for sop in items[split*n:(split+1)*n]:
            digest.update(sop.encode()+b'\0')
            ref=relative(sop)
            available=all(v in vocab for _,row in ref for k,t,v in row if t==STR)
            x=enc.sentence(sop)[0].astype('e').astype('f')
            proposal=dec.circuit(x)
            c.update(measure(ref,proposal,available))
        report['lengths'][group]=c
        report['total'].update(c)
        print(dim,group,c['available_exact'],c['available'],c['all_exact'],c['tested'],round(time.monotonic()-t0,2),flush=True)
    report.update(seconds=round(time.monotonic()-t0,2),digest=digest.hexdigest())
    write(root/f'recovery-{split}-{dim}.json',report)
if __name__=='__main__':
    if sys.argv[1]=='sample':sample()
    else:run(int(sys.argv[1]),int(sys.argv[2]))
