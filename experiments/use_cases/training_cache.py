"""Align the real supervised choices to request metadata. No replicas from weighting."""
import os, json, gzip, struct
from hashlib import sha256
from pathlib import Path
from collections import Counter
from functools import lru_cache
import numpy as np
from context_depth import audit
from train import source, sha
from recipes import batches, DEST, MODULES


def require(ok,why):
    if not ok:raise ValueError(why)


def rows(d,menu,groups,simulation=False):
    m=menu['catalog']
    extra=audit(d,m,per_row=True)
    ids=d['wire'].tolist()
    cumulative=d['sizes'].cumsum()
    symbols=d['features'].astype('<u4',copy=False)
    @lru_cache(maxsize=300000)
    def symbol(i):
        n=int(d['sizes'][i])
        return struct.pack('<I',n)+symbols[cumulative[i]-n:cumulative[i]].tobytes()
    @lru_cache(maxsize=200000)
    def world(tokens):
        return sha256(b''.join(map(symbol,tokens))).hexdigest()
    labels=d['gold']
    stops=np.flatnonzero(labels[:,2]==0)
    require(len(stops)==len(d['lens']),'Missing STOP')
    cursor=0
    offset=0
    roles=extra['role_tags'].tolist()
    for group in groups:
        prior=[]
        for r in group:
            if r.get('example')=='context':
                prior.append(r['calls'])
                continue
            i=cursor
            if not simulation:
                require((r['split']=='dev')==d['dev'][i] and
                    MODULES[d['module'][i]]==r.get('module','common'),'Wrong row label')
            require(int(r['turn'])==extra['clock'][i],'Different session clock')
            head=extra['first'][i]
            keys=ids[extra['starts'][i]:head]
            if extra['roles'][i]:
                keys.extend(k for k in ids[head:extra['until'][i]] if roles[k])
            require(len(keys)==extra['state'][i],'Bad state boundary')
            end=stops[i]
            require(int(labels[offset,0])==int(labels[end,0])==i and end>offset,'Missing operation')
            yield [r['source'],r['session'],r['turn'],int(extra['clock'][i]),len(keys),
                   world(tuple(keys)),labels[offset:end,1:].tolist(),r['calls'],r['split'],
                   r['text'],r['syntax'].count('form=interrogative'),int(extra['gap'][i]),int(extra['claims'][i]),int(extra['nodes'][i]),prior]
            prior=[]
            cursor+=1
            offset=end+1
    require(len(stops)==cursor and offset==len(labels),'Incomplete input')


def main(folder,sim=None):
    manifest,_=source('typed')
    menu=json.loads((DEST/'typed/menu.json').read_bytes())
    target=folder/('base.gz' if sim is None else sim.name+'.gz')
    temp=target.with_suffix('.partial')
    if sim is None:
        path=DEST/'typed'/'wire.npz'
        require(sha(path)==manifest['arrays']['wire.npz'],'Changed compiled targets')
        with np.load(path,allow_pickle=False) as z:
            d={k:z[k] for k in z if k!='digest'}
        groups=(g for b in batches('typed',menu['stamps'],Counter()) for g in b)
        stamp=manifest['arrays']['wire.npz']
    else:
        from bank import encode
        data=json.loads((sim/'inputs.json').read_bytes())
        require(data['purpose']=='training' and all(sha(sim/p)==data[p] for p in ('groups.jsonl','report.json')),'Unverified simulation')
        groups=(g for raw in (sim/'groups.jsonl').read_bytes().splitlines() for g in json.loads(raw))
        d=encode(sim/'groups.jsonl',json.loads((sim/'report.json').read_bytes()),menu['catalog'])
        stamp=data['groups.jsonl']
    with gzip.open(temp,'wt',compresslevel=1) as out:
        print(json.dumps([manifest['menu'],manifest['dataset'],stamp]),file=out)
        for i,row in enumerate(rows(d,menu,groups,sim is not None)):
            print(json.dumps(row,ensure_ascii=False,separators=(',',':')),file=out)
            if i%100000==0:print(i,flush=True)
    temp.replace(target)
    print(i+1,'indexed in',target)


if __name__=='__main__':
    import sys
    main(*map(Path,sys.argv[1:]))
