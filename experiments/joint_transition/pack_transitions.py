"""Expose every observed prefix without the next response. Store target indices only on train."""
import argparse
import json
from multiprocessing import get_context
import os
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

import training_paths as parent
from training_paths import q,side
from wirevm.tools.joint_transition import transitions

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['JDATA'])
PLAN = q.sha((HERE/'protocol.md').read_bytes())
SPLITS = q.SPLITS


def init(split):
    global ds,syntax,train
    train = split=='train'
    if train:
        meta = parent.setup()
        ref = q.load(parent.HERE/'train.json')
        assert all(v==ref[k] for k,v in meta.items())
        ds,syntax = parent.ds,parent.syntax
    else:
        q.setup(split)
        ds,syntax = q.ds,q.syntax


def key(a):
    return [a.projection.contract.name,a.values,a.complete,a.projection.contract.transactional,
            a.projection.movement]


def label(proposals,obs):
    if obs is None:
        return 0
    for j,(method,args,ready,*_) in enumerate(proposals):
        if ready and (tuple(method),args)==obs[:2]:
            return 2+j
    return 1


def project(n):
    policy = parent.policies[side(n)] if train else q.policy
    prefix = []
    store = []
    for i,(text,call) in enumerate(ds[n]):
        if text is not None:
            prefix.append((text,syntax[text],call))
        if i%2:
            continue
        assert call is None
        obj = transitions(policy,prefix)
        proposals = list(map(key,obj.decisions))
        meta = label(proposals,ds[n][i+1][1]) if train else [obj.move,obj.serial,proposals]
        store.append((obj.features,obj.width,meta))
    return n,store


def arrays(split):
    path = HERE/(split+'.json')
    record = q.load(path)
    assert record['protocol']==PLAN
    for k in ('inputs','rows'):
        assert q.sha((STORE/record[k]['file']).read_bytes())==record[k]['sha256']
    with np.load(STORE/record['inputs']['file'],allow_pickle=False) as data:
        return {k:data[k] for k in data.files},json.loads((STORE/record['rows']['file']).read_bytes())


def run(split):
    start = perf_counter()
    init(split)
    print(split,'prepared',round(perf_counter()-start,1),flush=True)
    blocks,stages = [],[]
    steps = [0]
    width = None
    with get_context('fork').Pool(16) as pool:
        for idx,(name,turns) in enumerate(pool.imap(project,ds,chunksize=6),1):
            rows = []
            for mat,w,row in turns:
                if width is None:
                    width = w
                assert w==width and np.isfinite(mat).all()
                blocks.append(mat)
                rows.append(row)
                steps.append(steps[-1]+len(mat))
            stages.append((name,rows))
            if idx%500==0:
                print(split,idx,len(blocks),round(perf_counter()-start,1),flush=True)
    inputs = STORE/(split+'.npz')
    meta = STORE/(split+'.json')
    features = np.concatenate(blocks)
    np.savez(inputs,features=features,steps=np.array(steps),width=width)
    meta.write_text(json.dumps(stages,sort_keys=True,separators=(',',':')))
    def file(path):
        return dict(file=path.name,sha256=q.sha(path.read_bytes()))
    report = dict(protocol=PLAN,inputs=file(inputs),rows=file(meta),dialogues=len(stages),turns=len(blocks),
                  candidates=len(features),control=width,joint=features.shape[1])
    (HERE/(split+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(split,report,round(perf_counter()-start,1),flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('panels',choices=('train',*SPLITS),nargs='+')
    torch.set_num_threads(1)
    for panel in cli.parse_args().panels:
        run(panel)
