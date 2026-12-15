"""Penalized conditional maximum likelihood for exactly the E56 linear score table."""
import hashlib,json
import numpy as np
import torch
from data import ROOT,WORK,base
from experiments.e65_choice.assemble_choice import build


def sum_rows(x,ids,offsets):
    return torch.nn.functional.embedding_bag(ids,x,offsets,mode='sum',include_last_offset=True)


def run():
    torch.set_num_threads(8)
    policy=base().policy
    source=json.loads((ROOT/'training.json').read_text())
    with np.load(WORK/'training.npz',allow_pickle=False) as d:
        for key,sha in source['hashes'].items():
            assert hashlib.sha256(d[key].tobytes()).hexdigest()==sha
        y,ids,offsets=[torch.from_numpy(d[k].astype('int64')) for k in ('actions','ids','offsets')]
    rows=len(y)
    features,classes=policy['weights'].shape
    index=torch.arange(rows)
    # Two sparse count reductions compute XW and X^T(P-Y). No dense indicator matrix.
    order=torch.argsort(ids,stable=True)
    transpose=index.repeat_interleave(offsets.diff())[order]
    starts=torch.cat([torch.zeros(1,dtype=torch.long),torch.bincount(ids,minlength=features).cumsum(0)])
    bias=torch.from_numpy(policy['bias'].copy())
    weights=torch.zeros(features,classes)
    optimizer=torch.optim.LBFGS([weights,bias],max_iter=60,history_size=10,line_search_fn='strong_wolfe')
    losses=[]

    def objective():
        logits=sum_rows(weights,ids,offsets)+bias
        logp=logits.log_softmax(1)
        loss=-logp[index,y].sum()+.5*weights.square().sum()
        residual=logp.exp()
        residual[index,y]-=1
        bias.grad=residual.sum(dim=0)
        weights.grad=sum_rows(residual,transpose,starts)+weights
        if not torch.isfinite(loss):
            raise ValueError('nonfinite training loss')
        losses.append(float(loss))
        if len(losses)%10==0:
            print(len(losses),losses[-1],flush=True)
        return loss

    optimizer.step(objective)
    scales=weights.abs().amax(dim=0).clamp(min=1e-8)/127
    q=torch.round(weights/scales).to(torch.int8)
    np.savez_compressed(ROOT/'choice.npz',weights=q.numpy(),scales=scales.numpy(),bias=bias.numpy())
    archive=build(False)
    (WORK/'toolVSS-e65.zip').write_bytes(archive)
    report=dict(iterations=optimizer.state[weights]['n_iter'],evaluations=len(losses),
                initial=losses[0],final=float(objective()),penalty=1,bytes=len(archive),
                sha256=hashlib.sha256(archive).hexdigest())
    for name,params in [('original',policy),('joint',dict(weights=q.numpy(),scales=scales.numpy(),bias=bias.numpy()))]:
        scores=sum_rows(torch.from_numpy(params['weights']).float(),ids,offsets)*torch.from_numpy(params['scales'])+torch.from_numpy(params['bias'])
        report[name]=dict(training_correct=int((scores.argmax(1)==y).sum()),training_nll=float(-scores.log_softmax(1)[index,y].mean()))
    (ROOT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    run()
