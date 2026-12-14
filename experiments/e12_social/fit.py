"""Common pretraining start, nested volumes of social conversation, same optimization schedule."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import random
import shutil
import sys
import torch
from wirevm import archive, assistant, corpus, distribution
from wirevm.stream import batches
root=Path(__file__).parent
base=root.parent/'e11_scale'
sys.path.insert(0,str(base))
from social import run
from matched import train


def data(codec):
    result=[]
    for _,split,turns in corpus.load('social-practice'):
        if split!='train' or not all(all(t['circuits']) for t in turns):continue
        stats=Counter(items=1)
        for t in turns:
            target=t['role']=='assistant'
            for s in t['circuits']:
                stats['circuits']+=1
                n=1+s.count('\n')
                stats['wires']+=n
                if target:
                    stats['target_circuits']+=1
                    stats['target_wires']+=n
            stats['turn_ends']+=int(target)
        result.append((stats,list(codec.chunks(turns))))
    random.Random(229).shuffle(result)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--epochs',type=int,default=3)
    ap.add_argument('--sizes',nargs='+',type=int,default=[1000,4000,0])
    args=ap.parse_args()
    trace=json.loads((base/'pure-10'/'social.json').read_text())['replies']
    inputs=[dict(role='user',circuits=t['input']) for t in trace]
    with (base/'social.csv').open() as f:
        cases=list(csv.DictReader(f))
    assert all(r['user']==c['user'] for r,c in zip(trace,cases,strict=True))
    codec,_,_=assistant.load(args.models/'control/vsa-scale-10')
    pool=data(codec)
    for size in args.sizes:
        n=size or len(pool)
        folder=root/f'volume-{n}'
        folder.mkdir(exist_ok=True)
        stats=Counter()
        samples=[]
        for counts,rows in pool[:n]:
            stats.update(counts)
            samples.extend(rows)
        groups=list(batches(samples,random.Random(37),20))
        assert sum(len(g[1]) for g in groups)==stats['target_wires']+stats['target_circuits']+stats['turn_ends']
        print(n,stats,flush=True)
        work=args.models/f'social-{n}'
        origin=work/'vsa-scale-10'
        origin.mkdir(parents=True,exist_ok=True)
        shutil.copy(args.models/'control/vsa-scale-10/assistant.zip',origin/'assistant.zip')
        shutil.copy(args.models/'decoder-scale/decodeNL.zip',origin/'decodeNL.zip')
        log,bundle,out=train(10,work,codec,groups,dict(stats,source='social-practice',base='pure-10',sample_seed=229),args.epochs)
        bundle=args.models/f'chat-social-{n}.zip'
        log['distribution']=distribution.build(out,bundle)
        (folder/'train.json').write_text(json.dumps(log,indent=2)+'\n')
        results=run(bundle,cases,inputs)
        (folder/'social.json').write_text(json.dumps(results,indent=2)+'\n')
        print('complete',n,flush=True)
