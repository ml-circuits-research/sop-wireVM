"""Prepare complete speaker points on CPU and reuse them across epochs and objectives."""
import csv,hashlib,json,os,sys,time,shutil
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from wirevm import corpus,reading
from wirevm.stream import convert
from wirevm.reply import ReplyFields
from recovery import root,base,work,write

previous=root.parent/'e16_transfer'
names=json.loads((previous/'train.json').read_text())['planned']
social=['paired-social','paired-recall','paired-polarity','social-practice','practice-values','practice-continuity']

def source(name):
    if name=='selected':
        expected=json.loads((previous/'selection.json').read_text())['sha256']
        with (base/'e16/selected.jsonl').open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==expected
        return expected
    with (corpus.folder(name)/'manifest.csv').open() as f:
        return next(csv.DictReader(f))['sha256']

def rows(name):
    if name=='selected':
        with (base/'e16/selected.jsonl').open() as f:
            for line in f:
                domain,uid,index,u,a=json.loads(line)
                yield f'{domain}/{uid}/{index}',[u,a]
    elif name in social:
        sys.path.insert(0,str(root.parent/'e18_topics'))
        from questions import practice
        yield from practice(name)
    else:
        for uid,split,ts in corpus.load(name):
            if split!='train' or not all(all(t['circuits']) for t in ts):continue
            seq=convert(ts)
            if any(t['role']=='assistant' for t in seq):yield uid,seq

def quantize(x):
    return np.clip(np.rint(x*24),-127,127).astype(np.int8)

def folder(dim):
    return work/f'd{dim}'

def signature(dim,schema):
    code=[Path('wirevm')/f'{name}.py' for name in ['fields','vss','model','reply','sop']]
    h=hashlib.sha256(json.dumps([dim,schema,24,'turn-v1'],sort_keys=True).encode())
    for path in code:h.update(path.read_bytes())
    return h.hexdigest()

def build(job):
    dim,name=job[:2]
    start=time.monotonic()
    schema=reading.declared_schema()
    prefix=(job[2] if len(job)==3 else folder(dim))/name
    args=dict(source=source(name),version=signature(dim,schema),dim=dim)
    if prefix.with_suffix('.json').exists() and prefix.with_suffix('.bin').exists():
        meta=json.loads(prefix.with_suffix('.json').read_text())
        assert all(meta[k]==v for k,v in args.items())
        return name,meta
    if shutil.disk_usage(work).free < 12*1024**3:raise RuntimeError('low disk space')
    enc=ReplyFields(dim,schema)
    counts=Counter()
    ids=hashlib.sha256()
    digest=hashlib.sha256()
    seen={}
    offsets=[0]
    lookup=[]
    roles=[]
    lengths=Counter()
    with prefix.with_suffix('.tmpdata').open('wb') as f:
        for uid,seq in rows(name):
            ids.update((uid+'\n').encode())
            counts['items']+=1
            for t in seq:
                sops=t['circuits']
                target=t['role']=='assistant'
                speaker=('user','assistant','system').index(t['role'])
                key=hashlib.sha256('\0'.join(sops).encode()).digest()
                if key not in seen:
                    p=quantize(enc.reply(sops))
                    digest.update(p)
                    f.write(p)
                    seen[key]=len(seen)
                lookup.append(seen[key])
                roles.append(speaker)
                n=sum(s.count('\n')+1 for s in sops)
                for pre in ('','target_') if target else ('',):
                    counts[pre+'wires']+=n
                    counts[pre+'circuits']+=len(sops)
                    counts[pre+'turns']+=1
                if target:lengths[next(k for k in (7,15,24,40,64,128,100000) if n<=k)]+=1
            offsets.append(len(lookup))
    prefix.with_suffix('.tmpdata').replace(prefix.with_suffix('.bin'))
    np.savez(prefix.with_suffix('.npz'),offsets=np.asarray(offsets,np.int32),
             lookup=np.asarray(lookup,np.int32),roles=np.asarray(roles,np.uint8))
    stats=dict(**args,stats=counts,ids=ids.hexdigest(),sha256=digest.hexdigest(),lengths=lengths,
               unique=len(seen),bytes=len(seen)*dim,seconds=round(time.monotonic()-start,2))
    write(prefix.with_suffix('.json'),stats)
    print(name,counts['items'],counts['wires'],counts['turns'],len(seen),stats['seconds'],flush=True)
    return name,stats

def main(dim,workers):
    folder(dim).mkdir(parents=True,exist_ok=True)
    order=social+['selected']+names
    with ProcessPoolExecutor(workers) as pool:
        results=dict(pool.map(build,[(dim,name) for name in order]))
    write(root/f'cache-{dim}.json',results)
if __name__=='__main__':main(int(sys.argv[1]),int(sys.argv[2]))
