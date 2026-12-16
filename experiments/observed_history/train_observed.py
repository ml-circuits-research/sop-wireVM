"""Remove system language in the original demonstration histories, then use the same fit."""
import json
import os
from pathlib import Path
from multiprocessing import get_context
from time import perf_counter
from unittest.mock import patch

import numpy as np
import torch
import learn_transition as original
import pack_transitions as pack
from pack_transitions import q,side,parent,key,label
from wirevm.tools.joint_transition import transitions

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['ODATA'])
PLAN = q.sha((HERE/'protocol.md').read_bytes())


def project(uid):
    policy = parent.policies[side(uid)]
    prefix = []
    turns = pack.ds[uid]
    observations = []
    for t in range(0,len(turns),2):
        text = turns[t][0]
        prefix.append((text,pack.syntax[text],None))
        options = transitions(policy,prefix)
        call = turns[t+1][1]
        target = label(list(map(key,options.decisions)),call)
        observations.append((options.features,options.width,target))
        prefix.append(('',None,call))
    return uid,observations


def prepare():
    start = perf_counter()
    pack.init('train')
    buf, steps, targets = [], [0], []
    width = None
    with get_context('fork').Pool(16) as pool:
        for i,(uid,series) in enumerate(pool.imap(project,pack.ds,chunksize=6),1):
            y = []
            for x,w,t in series:
                if width is None:
                    width = w
                assert w == width and np.isfinite(x).all()
                buf.append(x)
                steps.append(steps[-1]+len(x))
                y.append(t)
            targets.append([uid,y])
            if i%1000==0:
                print(i,len(buf),round(perf_counter()-start,1),flush=True)
    x = np.concatenate(buf)
    path = STORE/'train.npz'
    np.savez(path,features=x,steps=np.array(steps),width=width)
    rows = STORE/'targets.json'
    rows.write_text(json.dumps(targets,separators=(',',':')))
    return dict(inputs=q.sha(path.read_bytes()),targets=q.sha(rows.read_bytes()),
                width=width,candidates=len(x),turns=len(buf),dialogues=len(targets))


def learn(meta):
    data = STORE/'train.npz'
    labels = STORE/'targets.json'
    assert meta['inputs']==q.sha(data.read_bytes()) and meta['targets']==q.sha(labels.read_bytes())
    src,prev = pack.arrays('train')
    with np.load(data,allow_pickle=False) as z:
        raw,x,mask = original.tensors(z)
        offsets = z['steps']
    rows = q.load(labels)
    assert [(uid,len(y)) for uid,y in rows]==[(uid,len(y)) for uid,y in prev]
    y = torch.tensor([k for _,a in rows for k in a])
    ref = torch.tensor([k for _,a in prev for k in a])
    assert len(y)==164982 and ((y==0)==(ref==0)).all()
    assert meta['width']==int(src['width'])
    # Identical initial observations must give identical proposal matrices.
    i = 0
    matrix = raw.numpy()
    for j,(_,a) in enumerate(rows):
        start,end = offsets[i:i+2]
        p,s = src['steps'][i:i+2]
        assert a[0]==prev[j][1][0] and np.array_equal(src['features'][p:s],matrix[start:end])
        i += len(a)
    changes = dict(waits=int((y==0).sum()),absent=int((y==1).sum()),available=int((y>=2).sum()),
                   gained=int(((y>=2)&(ref==1)).sum()),lost=int(((ref>=2)&(y==1)).sum()))
    print(changes,flush=True)
    with patch.object(original,'STORE',STORE):
        fit=original.fit('observed',raw,x,mask,y,meta['width'])
    assert fit['parameters']==q.load(pack.HERE/'fit.json')['scores']['parameters']
    return dict(protocol=PLAN,source=q.sha((pack.HERE/'train.json').read_bytes()),
                **meta,**changes,model=fit)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--reuse',action='store_true')
    args=parser.parse_args()
    index=STORE/'pack.json'
    torch.set_num_threads(1)
    if not args.reuse:
        index.write_text(json.dumps(prepare()))
    torch.set_num_threads(2)
    report=learn(q.load(index))
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
