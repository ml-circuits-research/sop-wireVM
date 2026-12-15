"""Construct a conditional assignment problem at each demonstrated training call."""
import json
import os
from pathlib import Path
from multiprocessing import get_context
from time import perf_counter

import numpy as np
import torch

import training_paths as base
from training_paths import q,side
from wirevm.tools.joint_transition import bind
from wirevm.tools.assignment_space import project

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['CDATA'])
PLAN = q.sha((HERE/'protocol.md').read_bytes())
PARENT = HERE.parent/'joint_transition'


@torch.inference_mode()
def examples(n):
    policy = base.policies[side(n)]
    machine = policy.base.policy.dialogue.interpreter
    prefix = []
    previous = None
    rows = []
    for j,(text,call) in enumerate(base.ds[n]):
        if call:
            name,target = call[:2]
            c = machine.menu[name[0]]
            idx = next(i for i,m in enumerate(c) if m.name==name)
            local = idx+2 if previous==name[0] else None
            d,_ = bind(policy,prefix,machine.context(prefix),c[idx],local)
            s = project(policy,prefix,d)
            rows.append((n,j-1,s.sizes,s.x,s.anchor,s.links,s.targets(target)))
            previous = name[0]
        prefix.append((text,base.syntax[text],call))
    return rows


def prepare():
    start = perf_counter()
    meta = base.setup()
    old = q.load(base.HERE/'train.json')
    assert all(old[k]==v for k,v in meta.items())
    turns,roles,features,anchors,edges,y,names = [],[],[],[],[],[],[]
    with get_context('fork').Pool(15) as pool:
        for j,rows in enumerate(pool.imap(examples,base.ds,chunksize=8),1):
            for n,t,sizes,x,h,links,targets in rows:
                assert len(sizes)==len(targets) and sum(sizes)==len(x)
                assert links.shape==(len(x),len(h))
                turns.append((len(sizes),len(h),len(x)))
                names.append((n,t))
                roles.extend(sizes)
                features.append(x)
                anchors.append(h)
                edges.append(links.ravel())
                y.extend(targets)
            if j%2000==0:
                print(j,len(turns),len(roles),round(perf_counter()-start,1),flush=True)
    assert len(turns)==50623 and len(roles)==208461
    f = STORE/'lattice.npz'
    x = np.concatenate(features)
    assert np.isfinite(x).all()
    np.savez(f,x=x,sizes=roles,turns=turns,anchor=np.concatenate(anchors),links=np.concatenate(edges),targets=y)
    identity = json.dumps(names,separators=(',',':')).encode()
    (STORE/'locations.json').write_bytes(identity)
    report = dict(protocol=PLAN,parent=q.sha((base.HERE/'train.json').read_bytes()),sha256=q.sha(f.read_bytes()),
                  locations=q.sha(identity),calls=len(turns),roles=len(roles),unavailable=y.count(-1),
                  rows=len(x),features=x.shape[1],maxima=np.max(turns,0).tolist(),max_options=max(roles))
    print(report,flush=True)
    (HERE/'training.json').write_text(json.dumps(report,indent=2)+'\n')


def load_training():
    ref = q.load(HERE/'training.json')
    path = STORE/'lattice.npz'
    assert PLAN==ref['protocol'] and ref['sha256']==q.sha(path.read_bytes())
    with np.load(path,allow_pickle=False) as f:
        return {k:f[k] for k in f.files}


if __name__=='__main__':
    torch.set_num_threads(1)
    prepare()
