"""Evaluate existing weights on the unique menus presented during training."""
import json
import numpy as np
import torch
from train_budget import q,HERE,original,SEEDS,load as from_passes
from train_volume import training_ids,load as from_volume


def outcome(gold,pred):
    n=int(len(gold))
    return dict(n=n,correct=(pred==gold[:,None]).sum(0).tolist())


@torch.inference_mode()
def score(nets,allowed):
    models=[net.to(device) for net in nets]
    # A class is evaluated once per actual unique history, regardless of exposure count.
    selected=np.flatnonzero(allowed)
    selected=selected[np.argsort(lengths[selected],kind='stable')]
    batches=[]
    for start in range(0,len(selected),256):
        batch=selected[start:start+256]
        i=torch.as_tensor(batch,device=device)
        cols=np.arange(lengths[batch].max())
        valid=cols<lengths[batch,None]
        indices=torch.as_tensor(np.where(valid,offsets[batch,None]+cols,0),device=device)
        features=x[indices]
        mask=torch.as_tensor(valid,device=device)
        probs=torch.stack([m(points[i],features,mask).softmax(-1) for m in models])
        probs=torch.cat((probs,probs.mean(0,keepdim=True)))
        assert torch.isfinite(probs).all()
        pred=probs.argmax(-1)
        pred[(probs==probs.amax(-1,keepdim=True)).sum(-1)>1]=0
        batches.append(pred.T.cpu().numpy())
    pred=np.concatenate(batches)
    groups={'request':targets[selected]>0,
            'other_service':(targets[selected]==0)&(ranks[selected]>=0),'social':ranks[selected]<0}
    return {name:outcome(targets[selected[subset]],pred[subset]) for name,subset in groups.items()}


if __name__=='__main__':
    torch.set_num_threads(1)
    ranks,n=training_ids()
    device='cuda' if torch.cuda.is_available() else 'cpu'
    data=original.STORE/'inputs.npz'
    assert q.sha(data.read_bytes())==q.load(HERE/'fit.json')['inputs']
    with np.load(data,allow_pickle=False) as z:
        lengths=z['lengths']
        targets=z['targets']
        points=torch.as_tensor(z['points'],device=device)
        x=torch.as_tensor(z['features'],device=device)
    offsets=np.cumsum(lengths)-lengths
    report=dict(order=[*SEEDS,'average_probabilities'],device=device)
    report['passes']={k:score(v,ranks<n) for k,v in from_passes().items()}
    report['volume']={k:(score(v,ranks<n*k//100) if k<100 else report['passes'][12])
                      for k,v in from_volume().items()}
    (HERE/'training-fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
