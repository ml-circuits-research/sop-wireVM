"""Replay the original binding view only as long as a policy still matches the dialogue."""
from multiprocessing import get_context
from pathlib import Path
import json
import os

import torch
from hidden import selector
from menus import q,pack
from wirevm.tools.joint_transition import transitions

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['C'])
DESIGN=q.sha((HERE/'protocol.md').read_bytes())
CUTS=(.9,.75,.6,0.)


@torch.inference_mode()
def run(uid):
    history=[]
    turns=q.ds[uid]
    outcome=[0]*len(CUTS)
    for t in range(0,len(turns),2):
        text=turns[t][0]
        history.append((text,q.syntax[text],None))
        opts=transitions(q.policy,history)
        x=torch.from_numpy(opts.features)[None]
        logits=model(x,torch.ones(x.shape[:2],dtype=torch.bool))
        idx=int(model.choose(logits).item())
        p=float(logits.softmax(-1)[0,idx])
        proposal=opts.action(idx)
        tx=bool(proposal and opts.decisions[idx-2].projection.contract.transactional)
        actions=[proposal if p>=c else None for c in CUTS]
        obs=turns[t+1][1]
        own=None
        for i,action in enumerate(actions):
            if outcome[i]:
                continue
            if action==(obs[:2] if obs else None):
                own=action
            else:
                outcome[i]=1+int(tx) if action else 3
        if all(outcome):
            break
        history.append(('',None,(*own,obs[2]) if own else None))
    return uid,outcome


if __name__=='__main__':
    torch.set_num_threads(1)
    model=selector()
    meta=dict(protocol=DESIGN)
    for split in pack.SPLITS:
        q.setup(split)
        with get_context('fork').Pool(7) as pool:
            results=list(pool.imap(run,q.ds,chunksize=5))
        path=STORE/f'{split}.json'
        path.write_text(json.dumps(results,separators=(',',':')))
        meta[split]=q.sha(path.read_bytes())
        print(split,len(results),flush=True)
    (HERE/'original.json').write_text(json.dumps(meta,indent=2)+'\n')
