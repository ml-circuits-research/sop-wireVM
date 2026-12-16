"""Prepare compact classification input without changing the E48 VSA checkpoint."""
import csv,gzip,hashlib,json,os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from time import perf_counter
import numpy as np
from mine import WORK,ROOT,PRACTICE
from archive import records,fixtures
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools.moves import features,LIMIT


def social(row):
    mod,uid,n,label,text,previous,response,sops=row
    circuits=json.loads(sops)
    # Scope derived references to the exact sentence before computing features.
    wires=[]
    from wirevm import VM
    for i,sop in enumerate(circuits):
        parts={}
        VM(ctxt=parts,name=f's{i}').remember(sop)
        wires.extend(parts.values())
    return label,wires,previous,mod in PRACTICE,False


def old():
    for row in records('memory'):
        yield '@resolve',parse(multiline(row['syntax'])),'',True,False
    for row in records('reason'):
        wires=parse(multiline(row['input']))
        yield '@infer',wires,'',True,False
        if row['family'] not in ('statement','class','inverse'):
            yield '@infer',[w for w in wires if w.id.rsplit('.',1)[0]==wires[-1].id.rsplit('.',1)[0]],'Got it.',True,False
    _,queries,_=fixtures()
    for row in records('catalog'):
        yield '@inspect',parse(queries[row['prompt']]),'',True,True
    for r in records('social'):
        if r['family']=='follow':
            if int(hashlib.sha256(r['source'].encode()).hexdigest()[:4],16)%6==0:
                yield '@topics',parse(multiline(r['input'])),'',False,False
        elif r['family'].startswith('mood-'):
            for _ in range(5):
                yield r['target'],parse(multiline(r['input'])),'',True,False


def encode(part):
    n=len(part)
    ids=np.zeros((n,LIMIT),dtype=np.uint16)
    values=np.zeros((n,LIMIT),dtype=np.float16)
    ys=[]
    sources=[]
    for i,row in enumerate(part):
        label,wires,prev,practice,attached=social(row) if len(row)==8 else row
        a,b=features(wires,prev,catalog=attached)
        ids[i,:len(a)]=a
        values[i,:len(b)]=b
        ys.append(label)
        sources.append(practice)
    return ids,values,ys,sources


def batches(split):
    with gzip.open(WORK/(split+'.csv.gz'),'rt') as f:
        items=csv.reader(f)
        while batch:=list(islice(items,1024)):
            yield batch
    if split=='train':
        data=iter(old())
        while batch:=list(islice(data,1024)):
            yield batch


def prepare():
    start=perf_counter()
    with ProcessPoolExecutor(10) as pool:
        for split in ['train','dev']:
            arrays=list(pool.map(encode,batches(split)))
            ids,weights,names,src=[np.concatenate(parts) for parts in zip(*arrays)]
            print(split,len(ids),round(perf_counter()-start,1),Counter(names.tolist()).most_common(5),flush=True)
            np.savez(WORK/(split+'.npz'),ids=ids,weights=weights,names=names,src=src)


if __name__=='__main__':
    prepare()
