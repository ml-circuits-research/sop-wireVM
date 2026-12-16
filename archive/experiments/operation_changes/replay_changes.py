"""Check the first seed of both fits step by step without recorded system speech."""
from dataclasses import replace
import json
from multiprocessing import get_context
import numpy as np
import torch

from score_changes import load_sealed, HERE, SEEDS, MODES, GROUPS, pack, q
from freeze_changes import names, load
from wirevm.tools.operation_changes import ObservationFrame, assignments
from wirevm.tools.joint_transition import transitions, TransitionScorer
from wirevm.tools.read_policy import select_read


def expected(step,arm,column):
    menu,actions,_ = step
    idx = actions[arm][column]
    if idx<2:
        return None
    name,_,_,args = menu[idx-2]
    assert args[arm] is not None
    return tuple(name),args[arm]


@torch.inference_mode()
def check(uid):
    series = q.ds[uid]
    history = []
    active = np.ones((len(nets),2),bool)
    checked = np.zeros_like(active,dtype=int)
    for j,step in enumerate(sealed[uid]):
        if not active.any():
            break
        text = series[2*j][0]
        history.append((text,q.syntax[text],None))
        view = names.table.alternate(history,names.table.episode(history),names.syntax.__getitem__)
        original = transitions(q.policy,history,binding_view=view)
        frame = ObservationFrame(q.policy,view,table)
        spaces = [frame.project(d) for d in original.decisions]
        proposals = assignments(spaces,nets,boundary)
        choices = {}
        for i,(idx,proposed) in enumerate(zip(ids,proposals,strict=True)):
            if not active[i].any():
                continue
            x = original.features.copy()
            x[:,0] = [d.complete for d in proposed]
            opts = replace(original,decisions=tuple(proposed),features=x)
            logits = selector(torch.from_numpy(x)[None],torch.ones((1,len(x)),dtype=torch.bool))
            full = opts.action(int(TransitionScorer.choose(logits).item()))
            d = select_read(opts,logits[0])
            read = (d.projection.contract.name,d.values) if d else None
            for k,out in enumerate((full,read)):
                if active[i,k]:
                    assert out==expected(step,idx,k),(uid,j,i,k)
                    choices[i,k] = out
                    checked[i,k]+=1
        # The benchmark can supply an observation only for the action it recorded.
        call = series[2*j+1][1]
        own = None
        for key,action in choices.items():
            active[key] = action==(call[:2] if call else None)
            if active[key]:
                own = action
        history.append(('',None,(*own,call[2]) if own else None))
    return checked,active


if __name__=='__main__':
    torch.set_num_threads(1)
    boundary,all_nets,table,selector = load()
    ids = [g[0] for g in GROUPS[1:]]
    nets = [all_nets[i-1] for i in ids]
    info = q.load(HERE/'frozen.json')
    result = dict(seed=SEEDS[0],modes=MODES,policies=['all','read'])
    for split in pack.SPLITS:
        names.setup(split)
        sealed = dict(load_sealed(info,split,'hidden'))
        assert list(q.ds)==list(sealed)
        with get_context('fork').Pool(14) as pool:
            visits,finished = zip(*pool.imap(check,q.ds,chunksize=5))
        result[split] = dict(dialogues=len(visits),steps=np.sum(visits,axis=0).tolist(),
                             complete=np.sum(finished,axis=0).tolist())
        print(split,result[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
