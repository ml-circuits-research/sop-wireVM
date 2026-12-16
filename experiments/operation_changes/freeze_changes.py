"""Recreate the existing nominations and seal changed actions before accessing labels."""
import json
from multiprocessing import get_context
from time import perf_counter

import numpy as np
import torch

from bounds import HERE, STORE, PARENT, q
from menus import pack, names, VIEWS
from freeze_actions import archive, decide
from collect_changes import PLAN, associations
from learn_changes import MODES, SEEDS, models
from wirevm.tools.joint_transition import bind, TransitionScorer
from wirevm.tools.operation_changes import ObservationFrame, assignments

ORDER = ('previous',)+tuple(f'{m}_{s}' for m in MODES for s in SEEDS)
GROUPS = ([0],)+tuple([ORDER.index(f'{m}_{s}') for s in SEEDS] for m in MODES)


def load():
    boundary,networks = models()
    choices = [(n,i>=len(SEEDS)) for i,n in enumerate(networks)]
    path = HERE.parents[1]/'models/toolVSS/read-policy.npz'
    assert q.sha(path.read_bytes())==q.load(HERE.parent/'request_on_path/policy.json')['sha256']
    selector = TransitionScorer.load(path)
    assert selector.visible[:25].all() and not selector.visible[25:].any()
    return boundary,choices,associations('full'),selector


def proposal_spaces(uid,series,mode,table):
    history = []
    core = q.policy.base.policy
    machine = core.dialogue.interpreter
    spaces = []
    for j,(_,menu) in enumerate(series):
        text = q.ds[uid][2*j][0]
        history.append((text,q.syntax[text],None))
        view = names.table.alternate(history,names.table.episode(history),names.syntax.__getitem__)
        context = machine.context(view)
        frame = ObservationFrame(q.policy,view,table)
        for item in menu:
            c = core.catalog.methods[core.catalog.indices[tuple(item[0])]]
            d,_ = bind(q.policy,view,context,c,item[4])
            assert [list(c.name),*pack.key(d)[1:]]==item,(uid,j,c.name)
            spaces.append(frame.project(d))
        if j+1<len(series):
            system,call = q.ds[uid][2*j+1]
            history.append(('',None,call) if mode=='hidden' else (system,q.syntax.get(system),call))
    return spaces


def proposal_sets(uid,series):
    spaces = proposal_spaces(uid,series,mode,table)
    return [[s.original for s in spaces],*assignments(spaces,nets,boundary)]


@torch.inference_mode()
def freeze(uid):
    base,series = lookup[uid]
    sets = proposal_sets(uid,series)
    saved = []
    offset = 0
    for j,(move,menu) in enumerate(series):
        start,end = indices[base+j:base+j+2]
        assert end-start==len(menu)
        options = [ds[offset:offset+len(menu)] for ds in sets]
        offset+=len(menu)
        x = torch.from_numpy(matrix[start:end]).repeat(len(sets),1,1)
        ready = torch.tensor([[d.complete for d in ds] for ds in options])
        assert torch.equal(x[0,:,0].bool(),ready[0])
        x[:,:,0] = ready
        serial = (ready & x[:,:,3].bool()).any(1)
        scores = selector(x,torch.ones_like(ready))
        actions = decide(scores,x[:,:,4].bool())
        silent = torch.where(serial,0,move).tolist()
        proposals = [(name,tx,direction,[d.values if d.complete else None for d in row])
                     for (name,_,_,tx,direction),row in zip(menu,zip(*options,strict=True),strict=True)]
        saved.append((proposals,actions.tolist(),silent))
    assert offset==len(sets[0])
    return uid,saved


if __name__=='__main__':
    torch.set_num_threads(1)
    boundary,nets,table,selector = load()
    parent = PARENT/'frozen.json'
    frozen = dict(plan=PLAN,order=ORDER,fit=q.sha((HERE/'fit.json').read_bytes()),parent=q.sha(parent.read_bytes()))
    begin = perf_counter()
    for split in pack.SPLITS:
        names.setup(split)
        frozen[split]={}
        for mode in VIEWS:
            records,path = archive(split,mode,q.load(parent)[split][mode])
            with np.load(path,allow_pickle=False) as f:
                matrix,indices = f['features'],f['steps']
            lookup = {}
            t=0
            for uid,series in records:
                lookup[uid] = t,series
                t+=len(series)
            assert list(q.ds)==list(lookup) and t+1==len(indices)
            dest = STORE/f'{split}-{mode}.json'
            with get_context('fork').Pool(14) as pool, dest.open('w') as out:
                for i,record in enumerate(pool.imap(freeze,lookup,chunksize=5),1):
                    out.write(json.dumps(record,sort_keys=True,separators=(',',':'))+'\n')
                    if i%1000==0:
                        print(split,mode,i,round(perf_counter()-begin,2),flush=True)
            frozen[split][mode]=dict(file=dest.name,sha256=q.sha(dest.read_bytes()),turns=t)
            print(split,mode,t,round(perf_counter()-begin,2),flush=True)
    (HERE/'frozen.json').write_text(json.dumps(frozen,indent=2)+'\n')
