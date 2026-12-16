"""Separate reachable public features from private transition labels for the simulator."""
import argparse
import json
import os
from multiprocessing import get_context
from pathlib import Path
from time import perf_counter
import numpy as np
import torch

import pack_transitions as p
from hidden import selector, q
from arena import Arena
from wirevm.tools.acquisition import LocalView, other_change

HERE = Path(__file__).resolve().parent
STORAGE = Path(os.environ['LDATA'])
PROTOCOL = q.sha((HERE/'protocol.md').read_bytes())


def init(split):
    global views, population
    population = split
    p.init(split)
    schema = q.source(split if split!='soda' else 'test')[0]
    prior = selector()
    policies = p.parent.policies if split=='train' else [q.policy]
    views = [LocalView(schema,policy,prior) for policy in policies]


def expand(uid):
    view = views[p.side(uid) if population=='train' else 0]
    arena = Arena(p.ds[uid],p.syntax,population=='soda')
    nodes, inputs = [], []
    # A node in the cache can stand for several histories only if their public view agrees.
    def visit(order,asked):
        position = view.observe([arena.messages[i] for i in (0,*order)],asked)
        i = len(nodes)
        inputs.append(position.features)
        steps = []
        nodes.append([list(order),position.prior,steps])
        for a in position.choices:
            effect,child = -1,-1
            reply = arena.respond(a,order)
            if reply is not None:
                child,after = visit((*order,reply),(*asked,a))
                effect = int(other_change(position,a,after))
            steps.append([list(a.method) if a else [],a.role if a else '',int(bool(a and a.transactional)),
                          int(arena.correct(a)),child,effect])
        return i,position
    visit((),())
    return uid,(arena.end-1)//2,len(set(arena.index.values())),nodes,np.concatenate(inputs)


def build(split):
    start = perf_counter()
    init(split)
    inputs, metadata = [], []
    print('begin',split,len(p.ds),flush=True)
    with get_context('fork').Pool(14) as pool:
        for i,(uid,end,available,nodes,mat) in enumerate(pool.imap(expand,p.ds,chunksize=8),1):
            inputs.append(mat)
            metadata.append([str(i-1) if split=='soda' else uid,end,available,nodes])
            if i%1000==0:
                print(split,i,round(perf_counter()-start,2),flush=True)
    x = np.concatenate(inputs)
    assert np.isfinite(x).all()
    xt = STORAGE/(split+'.npy')
    yt = STORAGE/(split+'.json')
    np.save(xt,x,allow_pickle=False)
    yt.write_text(json.dumps(metadata,separators=(',',':')))
    report = dict(protocol=PROTOCOL,split=split,dialogues=len(metadata),
                  positions=sum(len(r[-1]) for r in metadata),choices=len(x),width=x.shape[1],
                  features=q.sha(xt.read_bytes()),arena=q.sha(yt.read_bytes()))
    (HERE/(split+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


def load(split):
    ref = q.load(HERE/(split+'.json'))
    assert ref['protocol']==PROTOCOL
    x,y = (STORAGE/(split+s) for s in ('.npy','.json'))
    assert q.sha(x.read_bytes())==ref['features'] and q.sha(y.read_bytes())==ref['arena']
    return np.load(x,allow_pickle=False),q.load(y)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('splits',nargs='+')
    torch.set_num_threads(1)
    for name in cli.parse_args().splits:
        build(name)
