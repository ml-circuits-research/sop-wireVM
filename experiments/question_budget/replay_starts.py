"""Separate the effect of random initialization from the ensemble predictions."""
import json
import torch
import replay_budget as replay
import train_budget as training
import train_volume as volume
from train_budget import HERE,STORE,q,SEEDS

CONFIGS=('early','usual','long','quarter','half')
ORDER=tuple(f'{cfg}_{s}' for cfg in CONFIGS for s in SEEDS)


if __name__=='__main__':
    torch.set_num_threads(1)
    base=training.load()
    sizes=volume.load()
    nets=(base[3],base[12],base[48],sizes[25],sizes[50])
    replay.questioners={f'{cfg}_{s}':[net] for cfg,group in zip(CONFIGS,nets,strict=True)
                        for s,net in zip(SEEDS,group,strict=True)}
    replay.PASSES=ORDER
    replay.CONTROL=None
    replay.DEST=STORE/'starts'
    replay.DEST.mkdir(exist_ok=True)
    _,replay.linked=replay.models()
    replay.adapt={'change':replay.p.models()['change']}
    meta=dict(order=ORDER,plan=training.PLAN,volume=volume.PLAN,
              fit=q.sha((HERE/'fit.json').read_bytes()),sizes=q.sha((HERE/'volume-fit.json').read_bytes()))
    for split in ('dev','test','soda'):
        meta[split]=replay.panel(split)
        print(split,meta[split],flush=True)
    (HERE/'starts.json').write_text(json.dumps(meta,indent=2)+'\n')
