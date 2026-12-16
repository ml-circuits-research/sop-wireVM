"""Run exactly the same evaluation using the checkpoints matched for training updates."""
import json
import torch
import replay_budget as replay
from train_volume import q,HERE,STORE,SIZES,PLAN,load


if __name__=='__main__':
    torch.set_num_threads(1)
    replay.questioners=load()
    replay.PASSES=SIZES
    replay.CONTROL=100
    replay.DEST=STORE/'volume'
    replay.DEST.mkdir(exist_ok=True)
    _,replay.linked=replay.models()
    replay.adapt={'change':replay.p.models()['change']}
    meta=dict(plan=PLAN,fit=q.sha((HERE/'volume-fit.json').read_bytes()),
              control=q.sha((HERE.parent/'question_sources/results.json').read_bytes()))
    for split in ('dev','test','soda'):
        meta[split]=replay.panel(split)
        print(split,meta[split],flush=True)
    (HERE/'volume-sealed.json').write_text(json.dumps(meta,indent=2)+'\n')
