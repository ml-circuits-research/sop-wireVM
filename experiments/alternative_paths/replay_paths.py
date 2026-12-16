"""Run the tool directly on its own observed prefixes and compare with the sealed predictions."""
import json
from multiprocessing import get_context
import numpy as np
import torch

from score_paths import saved,concrete,load_sealed,GROUPS,PARENT,MODES,SEEDS,pack,q,HERE
from learn_choices import networks
from held_choices import REL,names,load
from wirevm.tools.conditional_action import current_options,propose


@torch.inference_mode()
def check(uid):
    turns=q.ds[uid]
    history=[]
    active=np.ones((len(nets),2),bool)
    checked=np.zeros_like(active,dtype=int)
    series,expected=sealed[uid]
    for j,step in enumerate(series):
        if not active.any():
            break
        text=turns[2*j][0]
        history.append((text,q.syntax[text],None))
        observation=current_options(q.policy,history,names.table,names.syntax.__getitem__,table,model,boundary)
        choices={}
        for i,net in enumerate(nets):
            for k in range(2):
                if not active[i,k]:
                    continue
                d=propose(net,*observation,read_only=bool(k))
                out=(d.projection.contract.name,d.values) if d else None
                archived=concrete(step[0],int(expected[j,i,k]))
                assert out==(archived[0] if archived else None),(uid,j,i,k)
                choices[i,k]=out
                checked[i,k]+=1
        call=turns[2*j+1][1]
        own=None
        for key,out in choices.items():
            active[key]=out==(call[:2] if call else None)
            if active[key]:
                own=out
        history.append(('',None,(*own,call[2]) if own else None))
    return checked,active


if __name__=='__main__':
    torch.set_num_threads(1)
    boundary,upstream,table,_=load()
    model=upstream[REL-1][0]
    ids=[g[0]-1 for g in GROUPS[1:]]
    all_nets=list(networks())
    nets=[all_nets[i] for i in ids]
    info=q.load(PARENT/'frozen.json')
    result=dict(seed=SEEDS[0],modes=MODES,policies=['all','read'])
    for split in pack.SPLITS:
        names.setup(split)
        actions=saved(split,'hidden')[0][:,ids]
        t=0
        sealed={}
        for uid,steps in load_sealed(info,split,'hidden'):
            sealed[uid]=steps,actions[t:t+len(steps)]
            t+=len(steps)
        assert t==len(actions) and list(q.ds)==list(sealed)
        with get_context('fork').Pool(15) as pool:
            visits,finished=zip(*pool.imap(check,q.ds,chunksize=5))
        result[split]=dict(dialogues=len(visits),steps=np.sum(visits,axis=0).tolist(),
                           complete=np.sum(finished,axis=0).tolist())
        print(split,result[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
