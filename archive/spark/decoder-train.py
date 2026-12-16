"""Continue the larger E10 pointer decoder on the same E11 CSV domains as the predictor."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import time
import numpy as np
import torch
from torch.nn import functional as F

from wirevm import archive, decode_nl
from wirevm.decode_nl import DEVICE


def batches(lengths,indices,rng):
    jobs=[]
    groups={}
    for i in indices:
        n=int(lengths[i])
        groups.setdefault(n,[]).append(i)
    for length,group in groups.items():
        rng.shuffle(group)
        b=min(256,max(1,8192//length))
        for i in range(0,len(group),b):
            jobs.append((length,group[i:i+b]))
    rng.shuffle(jobs)
    return jobs


def train(args):
    torch.manual_seed(18)
    rng=random.Random(18)
    folder=args.directory/'decoder-pairs'
    parent=args.directory/'models/realize2/decodeNL.zip'
    model=decode_nl.load(parent).train()
    opt=torch.optim.AdamW(model.parameters(),lr=.0008,fused=DEVICE=='cuda')
    out=args.directory/'models/decoder-scale'
    out.mkdir(exist_ok=True,parents=True)
    plan=json.loads(args.plan.read_text())['planned']
    selected={}
    seen=set()
    report=dict(seed=18,initial='realize2',base_digest=hashlib.sha256(parent.read_bytes()).hexdigest(),
                device=DEVICE,epochs=args.epochs,sources={},completed=[])
    start=time.monotonic()
    for epoch in range(args.epochs):
        order=plan[:]
        if epoch:
            rng.shuffle(order)
            opt.param_groups[0]['lr']=.0003
        for name in order:
            path=folder/(name+'.npz')
            deadline=time.monotonic()+2200
            while not path.exists():
                if time.monotonic()>deadline: raise RuntimeError('no pairs for '+name)
                time.sleep(5)
            with np.load(path,allow_pickle=False) as f:
                if not epoch:
                    ids=[]
                    keys=f['keys']
                    for i,k in enumerate(keys):
                        digest=k.tobytes()
                        if digest in seen:continue
                        seen.add(digest)
                        ids.append(i)
                    selected[name]=np.asarray(ids,dtype=np.int32)
                    report['sources'][name]=dict(unique=len(ids),repeated=len(keys)-len(ids),
                        unaligned=int(f['unaligned']),identity=str(f['identity']))
                lengths=f['lengths']
                base=np.cumsum(lengths,dtype=np.int64)-lengths
                x=torch.tensor(f['x'].astype('i'),device=DEVICE)
                y=torch.tensor(f['labels'],dtype=torch.long,device=DEVICE)
            jobs=batches(lengths,selected[name],rng)
            errors=0.
            for n,indices in jobs:
                idx=torch.as_tensor(base[indices,None]+np.arange(n),device=DEVICE)
                pred=model(x[idx]).flatten(0,1)
                target=y[idx].flatten(0,1)
                loss=F.smooth_l1_loss(pred[:,0],target[:,0].float())
                loss+=F.cross_entropy(pred[:,1:],target[:,1],reduction='sum')/(target[:,1]!=-100).sum().clamp_min(1)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                errors+=loss.detach().item()
            del x,y
            report['completed'].append(dict(epoch=epoch+1,source=name,batches=len(jobs),
                                      mean_batch_loss=round(errors/max(len(jobs),1),5)))
            print(epoch+1,name,len(selected[name]),len(seen),round(time.monotonic()-start,2),flush=True)
            if len(report['completed'])%4==0 or name==order[-1]:
                archive.pack(out/'decodeNL.tmp',model,vocab=model.vocab,gaps=model.gaps,architecture='pointer-v1')
                (out/'decodeNL.tmp').replace(out/'decodeNL.zip')
                report.update(sentences=len(seen),bytes=(out/'decodeNL.zip').stat().st_size)
                path=args.report.with_suffix('.tmp')
                path.write_text(json.dumps(report,indent=2)+'\n')
                path.replace(args.report)
        if epoch==0:
            with (out/'train-keys.bin').open('wb') as f:
                for k in sorted(seen):f.write(k)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    ap.add_argument('--plan',type=Path,default=Path('experiments/e11_scale/train.json'))
    ap.add_argument('--report',type=Path,default=Path('experiments/e11_scale/decoder-train.json'))
    ap.add_argument('--epochs',type=int,default=2)
    train(ap.parse_args())
