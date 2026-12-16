"""Track a single uninterrupted training run at three fixed budgets per start."""
from pathlib import Path
import os
import json
import numpy as np
import torch
import fit_questions as original
from fit_questions import QuestionScorer,SEEDS,q

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['ZDATA'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
PASSES=(3,12,48)


def load():
    meta=q.load(HERE/'fit.json')
    assert meta['plan']==PLAN
    groups={}
    for epoch in PASSES:
        nets=[]
        for seed in SEEDS:
            info=meta['seeds'][str(seed)]['checkpoints'][str(epoch)]
            path=STORE/info['file']
            assert q.sha(path.read_bytes())==info['hash']
            nets.append(QuestionScorer.load(path))
        groups[epoch]=nets
    return groups


if __name__=='__main__':
    torch.set_num_threads(1)
    path=original.STORE/'inputs.npz'
    digest=q.sha(path.read_bytes())
    assert digest==q.load(original.HERE/'training.json')['hash']
    with np.load(path,allow_pickle=False) as z:
        lengths=z['lengths']
        point,x,y,b=[z[k] for k in ('points','features','targets','belongs')]
    data=(*(torch.as_tensor(a,device='cuda') for a in (point,x,y,b.astype(bool))),lengths)
    report=dict(plan=PLAN,inputs=digest,seeds={},device=torch.cuda.get_device_name(0))
    before=original.models()['coordinates']
    for seed,parent in zip(SEEDS,before,strict=True):
        checks={}
        def checkpoint(epoch,net):
            if epoch in PASSES:
                path=STORE/f'pass-{epoch}-{seed}.npz'
                net.save(path)
                item=dict(file=path.name,hash=q.sha(path.read_bytes()))
                if epoch==12:
                    a,b=net.state_dict(),parent.state_dict()
                    item['max_diff']=max((a[k].cpu()-b[k]).abs().max().item() for k in a)
                    print('control',seed,item['max_diff'],flush=True)
                checks[epoch]=item
        meta=original.fit(data,'coordinates',seed,epochs=max(PASSES),checkpoint=checkpoint,output=STORE)
        assert meta['initial']==q.load(original.HERE/'fit.json')['coordinates'][str(seed)]['initial']
        report['seeds'][seed]=dict(meta,checkpoints=checks)
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    load()
