"""Extract adjacent train turns from verified SOP sources for a searchVSS compatibility score."""
import csv,json,time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from wirevm import corpus
from wirevm.model import Encoder
from wirevm.sop import parse
from mine import base,root,panels,norm

folder=base/'adjacent'
practice=('paired-social','paired-polarity','practice-continuity','social-practice')
limit=12

def build(name):
    output=folder/(name+'.npz')
    natural=name.startswith('scale-soda-')
    manifest=corpus.folder(name)/'manifest.csv'
    while not manifest.exists():time.sleep(5)
    with manifest.open() as f:digest=next(csv.DictReader(f))['sha256']
    if output.exists():
        with np.load(output) as d:
            meta=json.loads(str(d['meta']))
            assert meta['source']==digest and meta['limit']==limit
            return name,meta
    counts=Counter()
    deny=panels()
    book=Encoder(384)
    # These integer offsets are local to this file. The network sees only wire point channels.
    codes=[np.zeros(384,dtype='e')]
    index={():0}
    def wire(w):
        key=tuple(word for _,v in w.strings() for word in v.lower().split())
        if key not in index:
            lex=sum((book.atom('input:'+s) for s in key),np.zeros(384,dtype='f'))
            index[key]=len(codes)
            codes.append((lex/max(1,np.linalg.norm(lex)/384**.5)).astype('e'))
        return index[key]
    pairs=[]
    for _,split,ts in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in ts):continue
        ids={}
        for i,(u,a) in enumerate(zip(ts,ts[1:])):
            if natural and u['role']==a['role']:continue
            if not natural and (u['role'],a['role'])!=('user','assistant'):continue
            if norm(u['text']) in deny:
                counts['excluded_panel']+=1
                continue
            for j in (i,i+1):
                if j in ids:continue
                values=[wire(w) for s in ts[j]['circuits'] for w in parse(s)]
                nonzero=[k for k in values if k]
                counts['wires']+=len(values)
                if len(nonzero)>limit:counts['truncated_turns']+=1
                ids[j]=nonzero[:limit]
            if ids[i] and ids[i+1]:
                pairs.append([ids[i],ids[i+1]])
                counts['observed_channels']+=len(ids[i])+len(ids[i+1])
    rows=np.zeros((len(pairs),2,limit),dtype='i')
    for j,pair in enumerate(pairs):
        for k,data in enumerate(pair):rows[j,k,:len(data)]=data
    meta=dict(source=digest,pairs=len(pairs),limit=limit,**counts)
    assert pairs
    with output.with_suffix('.tmp').open('wb') as f:
        np.savez(f,meta=json.dumps(meta),vectors=np.stack(codes),pairs=rows)
    output.with_suffix('.tmp').replace(output)
    return name,meta

if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    names=list(practice)+[f'scale-soda-{n:04d}' for n in range(145)]
    report={}
    path=root/'adjacent.json'
    with ProcessPoolExecutor(2) as pool:
        for name,info in pool.map(build,names):
            report[name]=info
            path.with_suffix('.tmp').write_text(json.dumps(report,indent=2)+'\n')
            path.with_suffix('.tmp').replace(path)
            print(name,info['pairs'],flush=True)
