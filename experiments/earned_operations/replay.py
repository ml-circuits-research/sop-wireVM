"""Recompute the first fit of each policy one observation at a time, through first mismatch."""
import json
from multiprocessing import get_context
import numpy as np
import torch

from menus import names, q, pack, HERE, STORE
from fit import SEEDS, ARMS
from freeze_actions import models, NAMES, archive
from wirevm.tools.joint_transition import transitions, TransitionScorer
from wirevm.tools.read_policy import select_read


@torch.inference_mode()
def check(uid):
    series = q.ds[uid]
    steps,expected = sealed[uid]
    history = []
    states = [None]*len(nets)
    active = np.ones((len(nets),2),bool)
    checked = np.zeros_like(active,dtype=int)
    for j,(move,actions) in enumerate(steps):
        if not active.any():
            break
        text = series[2*j][0]
        syntax = q.syntax[text]
        history.append((text,syntax,None))
        view = names.table.alternate(history,names.table.episode(history),names.syntax.__getitem__)
        menu = transitions(q.policy,history,binding_view=view)
        assert move==menu.move and json.loads(json.dumps([pack.key(o) for o in menu.decisions]))==actions
        point = torch.from_numpy(q.policy.base.policy.catalog.encode(syntax)[0])[None,None]
        x = torch.from_numpy(menu.features)[None,None]
        mask = torch.ones(x.shape[:3],dtype=torch.bool)
        choices = {}
        for i,net in enumerate(nets):
            if not active[i].any():
                continue
            logits,_,states[i] = net.step(point,x,mask,states[i])
            full = menu.action(int(TransitionScorer.choose(logits).item()))
            decision = select_read(menu,logits[0,0])
            read = (decision.projection.contract.name,decision.values) if decision else None
            for k,out in enumerate((full,read)):
                if active[i,k]:
                    assert out==menu.action(expected[j,i,k]),(uid,j,i,k)
                    choices[i,k] = out
                    checked[i,k]+=1
        # The held reference is inaccessible to the models. Keep only matching branches.
        call = series[2*j+1][1]
        own = None
        for key,act in choices.items():
            active[key] = act==(call[:2] if call else None)
            if active[key]:
                own = act
        history.append(('',None,(*own,call[2]) if own else None))
    return checked


if __name__=='__main__':
    torch.set_num_threads(1)
    weights = models()
    ids = [NAMES.index(f'{arm}_{SEEDS[0]}') for arm in ARMS]
    nets = [weights[NAMES[i]] for i in ids]
    info = q.load(HERE/'frozen.json')
    result = dict(seed=SEEDS[0],arms=ARMS,policies=['all','read'])
    for split in pack.SPLITS:
        names.setup(split)
        part = info[split]['hidden']
        rows,_ = archive(split,'hidden',part)
        path = STORE/(split+'-hidden-frozen.npz')
        assert q.sha(path.read_bytes())==part['predictions']
        with np.load(path,allow_pickle=False) as f:
            actions = f['actions'][:,ids,:]
        start,sealed = 0,{}
        for uid,series in rows:
            sealed[uid] = series,actions[start:start+len(series)]
            start+=len(series)
        assert start==len(actions) and list(q.ds)==list(sealed)
        with get_context('fork').Pool(14) as pool:
            visits = list(pool.imap(check,q.ds,chunksize=5))
        result[split] = dict(dialogues=len(visits),steps=np.sum(visits,axis=0).tolist())
        print(split,result[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
