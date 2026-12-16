"""Seal both action policies and pre/post log probabilities without loading test answers."""
import json
import numpy as np
import torch

from menus import HERE, STORE, VIEWS, pack, q
from fit import ARMS, SEEDS, DESIGN, BATCH, assemble, OperationForecast
from wirevm.tools.joint_transition import TransitionScorer

NAMES = ('previous',)+tuple(f'{mode}_{seed}' for mode in ARMS for seed in SEEDS)


def models():
    info = q.load(HERE/'fit.json')
    assert info['protocol']==DESIGN and info['seeds']==list(SEEDS)
    base = HERE.parents[1]/'models/toolVSS/read-policy.npz'
    assert q.sha(base.read_bytes())==q.load(HERE.parent/'request_on_path/policy.json')['sha256']
    nets = {'previous':TransitionScorer.load(base)}
    for mode in ARMS:
        for seed in SEEDS:
            meta = info['models'][str(seed)][mode]
            path = STORE/meta['file']
            assert q.sha(path.read_bytes())==meta['sha256']
            nets[f'{mode}_{seed}']=OperationForecast.load(path)
    assert tuple(nets)==NAMES
    return nets


def archive(split,view,manifest):
    path = STORE/(split+'-'+view)
    text = path.with_suffix('.json')
    matrix = path.with_suffix('.npz')
    assert q.sha(text.read_bytes())==manifest['rows']
    assert q.sha(matrix.read_bytes())==manifest['matrix']
    return q.load(text),matrix


def decide(scores,tx):
    best = TransitionScorer.choose(scores)
    prob = scores.softmax(-1)
    p = prob.gather(1,best[:,None]).squeeze(1)
    contract = tx.gather(1,(best-2).clamp_min(0)[:,None]).squeeze(1)
    read = (best>=2)&~contract&(2*p-1>prob[:,0])
    return torch.stack((best,best.masked_fill(~read,0)),1)


@torch.inference_mode()
def predict(data,model):
    values = []
    for ids in torch.arange(len(data.labels)).split(BATCH):
        points,x,mask = data.inputs(ids)
        valid = mask.any(-1)
        tx = x[valid][:,:,4].bool()
        if isinstance(model,TransitionScorer):
            score = model(x[valid],mask[valid])
            prior = torch.zeros((len(score),3))
        else:
            score,prior,_ = model.step(points,x,mask)
            score,prior = score[valid],prior[valid]
        assert torch.isfinite(prior).all() and torch.isfinite(score[:,:2]).all()
        values.append((decide(score,tx),score.log_softmax(-1),prior.log_softmax(-1)))
    return [torch.cat(parts) for parts in zip(*values,strict=True)]


if __name__=='__main__':
    torch.set_num_threads(2)
    nets = models()
    frozen = dict(design=DESIGN,fit=q.sha((HERE/'fit.json').read_bytes()),order=NAMES)
    for split in pack.SPLITS:
        info = q.load(STORE/(split+'-menus.json'))
        for view in VIEWS:
            meta = info[view]
            records,path = archive(split,view,meta)
            with np.load(path,allow_pickle=False) as f:
                data = assemble(split,records,f,'cpu')
            assert (data.labels==-100).all()
            results = [predict(data,net) for net in nets.values()]
            actions,logp,prior = (torch.stack(vals,1).numpy() for vals in zip(*results,strict=True))
            out = STORE/f'{split}-{view}-frozen.npz'
            np.savez(out,actions=actions,logp=logp,prior=prior)
            meta['predictions']=q.sha(out.read_bytes())
            print(split,view,actions.shape,flush=True)
            del data,results
        frozen[split]=info
    (HERE/'frozen.json').write_text(json.dumps(frozen,indent=2)+'\n')
