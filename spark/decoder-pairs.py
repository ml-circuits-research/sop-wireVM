"""Prepare compact, training-only decodeNL targets outside Git without retaining a full corpus in RAM."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import time
import zipfile

import numpy as np
from wirevm import corpus
from wirevm.decode_nl import align, features


def pairs(job):
    name,folder,initial=job
    manifest=corpus.folder(name)/'manifest.csv'
    deadline=time.monotonic()+1800
    while not manifest.exists():
        if time.monotonic()>deadline:
            raise RuntimeError('unavailable source '+name)
        time.sleep(10)
    with manifest.open() as f:
        digest=next(csv.DictReader(f))['sha256']
    with zipfile.ZipFile(initial) as z:
        cfg=z.read('config.json')
    path=folder/(name+'.npz')
    identity=digest+'-'+hashlib.sha256(cfg).hexdigest()
    if path.exists():
        with np.load(path) as f:
            if str(f['identity'])==identity:
                return name,len(f['lengths']),int(f['unaligned'])
    config=json.loads(cfg)
    vocab=config['vocab']
    gaps={v:i for i,v in enumerate(config['gaps'])}
    if len(vocab)>=65535:
        raise ValueError('use a wider dtype for this vocabulary')
    seen=set()
    keys=[]
    unaligned=0
    lengths=[]
    labels=[]
    attrs=[]
    for _,split,ts in corpus.load(name):
        if split!='train':continue
        for t in ts:
            for text,s in zip(t['texts'],t['circuits'],strict=True):
                if not s or text in seen:continue
                seen.add(text)
                feats=features(s)
                aligned=align([v for v,_ in feats],text)
                if not aligned:
                    unaligned+=1
                    continue
                order,spaces=aligned
                delta=[0]*len(order)
                for j,i in enumerate(order):
                    delta[i]=(j-i,gaps.get(spaces[j],-100))
                labels.extend(delta)
                attrs.extend([[vocab[v] for v in a if v in vocab] for _,a in feats])
                keys.append(hashlib.sha256(text.encode()).digest())
                lengths.append(len(order))
    x=np.zeros((len(attrs),max(1,max(map(len,attrs)))),dtype=np.uint16)
    for i,a in enumerate(attrs):
        x[i,:len(a)]=a
    tmp=path.with_suffix('.tmp.npz')
    np.savez_compressed(tmp,identity=identity,keys=np.asarray(keys,dtype='V32'),
                        lengths=np.asarray(lengths,dtype='i'),x=x,
                        labels=np.asarray(labels,dtype='i'),unaligned=unaligned)
    tmp.replace(path)
    return name,len(lengths),unaligned


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    ap.add_argument('--plan',type=Path,default=Path('experiments/e11_scale/train.json'))
    ap.add_argument('--workers',type=int,default=3)
    args=ap.parse_args()
    folder=args.directory/'decoder-pairs'
    folder.mkdir(exist_ok=True,parents=True)
    init=args.directory/'models/realize2/decodeNL.zip'
    plan=json.loads(args.plan.read_text())['planned']
    with ProcessPoolExecutor(args.workers) as pool:
        for result in pool.map(pairs,[(n,folder,init) for n in plan]):
            print(*result,flush=True)
