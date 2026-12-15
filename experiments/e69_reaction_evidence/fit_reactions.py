"""Sparse multinomial regression. The only inputs are values and roles on the user's wires."""
import gzip,hashlib,json
import numpy as np
import torch
from react_data import WORK,ROOT,LABELS
from fit_choice import sum_rows


def read():
    report=json.loads((ROOT/'source.json').read_text())['train']
    h=hashlib.sha256()
    batches=[]
    for i in range(110):
        h.update(gzip.decompress((WORK/f'{i:03}.jsonl.gz').read_bytes()))
        with np.load(WORK/f'{i:03}.npz',allow_pickle=False) as f:
            batches.append((f['features'],f['lengths'],f['labels']))
    assert h.hexdigest()==report['input_sha256']
    keys,counts,y=[np.concatenate(b) for b in zip(*batches,strict=True)]
    assert len(y)==report['stats']['positions'] and len(keys)==counts.sum()
    assert np.bincount(y,minlength=len(LABELS)).tolist()==[report['labels'].get(t,0) for t in LABELS]
    vocab,ids,df=np.unique(keys,return_inverse=True,return_counts=True)
    keep=df>=5
    used=keep[ids]
    ends=np.r_[0,np.cumsum(counts)]
    offsets=np.r_[0,np.cumsum(used)][ends]
    ids=(np.cumsum(keep)-1)[ids[used]]
    indices,y=np.unique(y,return_inverse=True)
    return np.array(LABELS)[indices],vocab[keep],df[keep],ids,offsets,y


def fit():
    torch.set_num_threads(9)
    names,vocab,df,ids,offsets,y=read()
    info=dict(rows=len(y),features=len(vocab),decisions=names.tolist(),occurrences=len(ids))
    print(info,flush=True)
    y,ids,offsets=[torch.from_numpy(x.astype(np.int64)) for x in (y,ids,offsets)]
    rows=len(y)
    index=torch.arange(rows)
    order=torch.argsort(ids,stable=True)
    transpose=index.repeat_interleave(offsets.diff())[order]
    starts=torch.cat([torch.zeros(1,dtype=torch.long),torch.bincount(ids,minlength=len(vocab)).cumsum(0)])
    del order
    prior=torch.bincount(y).float()/rows
    bias=prior.log()
    weights=torch.zeros(len(vocab),len(names))
    optimizer=torch.optim.LBFGS([weights,bias],max_iter=60,history_size=10,line_search_fn='strong_wolfe')
    losses=[]
    penalty=4.

    def objective():
        logits=sum_rows(weights,ids,offsets)+bias
        logp=logits.log_softmax(1)
        loss=-logp[index,y].sum()+.5*penalty*weights.square().sum()
        residual=logp.exp()
        residual[index,y]-=1
        bias.grad=residual.sum(dim=0)
        weights.grad=sum_rows(residual,transpose,starts)+penalty*weights
        if not torch.isfinite(loss):
            raise ValueError('nonfinite training loss')
        losses.append(float(loss))
        if len(losses)%10==0:
            print('iteration evaluations',len(losses),losses[-1],flush=True)
        return loss

    optimizer.step(objective)
    scales=weights.abs().amax(dim=0).clamp(min=1e-8)/127
    q=torch.round(weights/scales).to(torch.int8)
    logits=sum_rows(q.float(),ids,offsets)*scales+bias
    stats=dict(iterations=optimizer.state[weights]['n_iter'],loss_initial=losses[0],loss_final=float(objective()),
               penalty=penalty,train_top=int((logits.argmax(1)==y).sum()),
               nll=float(-logits.log_softmax(1)[index,y].mean()))
    info.update(stats)
    np.savez_compressed(WORK/'raw.npz',reaction_names=names,reaction_vocab=vocab,reaction_df=df.astype(np.int32),
                        reaction_weights=q.numpy(),reaction_scales=scales.numpy(),reaction_bias=bias.numpy())
    (ROOT/'training.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info,flush=True)


if __name__=='__main__':
    fit()
