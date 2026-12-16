"""Predict on every archived prefix independently of any held outcome."""
import json
import numpy as np
import torch

from learn_choices import HERE, STORE, DESIGN, NAMES, networks, q, BATCH, assemble
from held_choices import ROOT, VIEWS, pack, archive
from wirevm.tools.conditional_action import concrete_arms


@torch.inference_mode()
def choose(dataset,net):
    predicted=[]
    for ids in torch.arange(len(dataset.points)).split(BATCH):
        point,x,mask = dataset.inputs(ids)
        method,args = net(point,x,mask)
        scores = net.combine(method,args)
        assert torch.isfinite(scores[:,:2]).all()
        assert torch.allclose(scores.exp().sum(1),torch.ones(len(ids)),atol=1.e-6)
        predicted.append(concrete_arms(scores,x[...,4].bool()))
    return torch.cat(predicted,0).numpy()


def held(split,view,info):
    assert info['protocol']==DESIGN
    assert info['parent']==q.sha((HERE.parent/'operation_changes/frozen.json').read_bytes())
    file = info[split][view]
    path = STORE/file['file']
    assert q.sha(path.read_bytes())==file['sha256']
    evidence = np.load(path,allow_pickle=False)
    records,matrix = archive(split,view,q.load(ROOT/'frozen.json')[split][view])
    with np.load(matrix,allow_pickle=False) as src:
        features,offsets = src['features'],src['steps']
    data = assemble(split,records,features,offsets,evidence,'cpu')
    # Preserve the original silent local movement when there was no feasible prior action.
    prior = features[:,3].astype(bool)
    valid = evidence[:,:2].astype(bool)
    serial = np.logical_or.reduceat(prior[:,None]&np.column_stack((valid[:,0],valid.any(1))),
                                    offsets[:-1],axis=0)
    move = np.array([m for _,turns in records for m,_ in turns])
    return data,np.where(serial,0,move[:,None])


if __name__=='__main__':
    torch.set_num_threads(2)
    nets=list(networks())
    details = q.load(HERE/'held.json')
    info=dict(protocol=DESIGN,held=q.sha((HERE/'held.json').read_bytes()),
              fit=q.sha((HERE/'fit.json').read_bytes()),order=NAMES[1:])
    for split in pack.SPLITS:
        info[split]={}
        for view in VIEWS:
            data,silent=held(split,view,details)
            actions=np.stack([choose(data,net) for net in nets],axis=1)
            path=STORE/f'{split}-{view}-actions.npz'
            np.savez(path,actions=actions,silent=silent)
            info[split][view]=dict(sha256=q.sha(path.read_bytes()),file=path.name,positions=len(actions))
            print(split,view,actions.shape,flush=True)
    (HERE/'frozen.json').write_text(json.dumps(info,indent=2)+'\n')
