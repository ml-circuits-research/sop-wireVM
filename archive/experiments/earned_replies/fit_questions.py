"""Paired fits with identical option sets and starting parameters."""
import json
from time import perf_counter
import numpy as np
import torch

from prepare_replies import HERE,STORE,PLAN,q
from wirevm.tools.question_coordinates import QuestionScorer,loss

SEEDS=(731,732,733)
MODES=('exact','coordinates')


def fit(dataset,mode,seed,*,epochs=12,checkpoint=None,output=STORE):
    start=perf_counter()
    point,features,y,links,lengths=dataset
    device=features.device
    torch.manual_seed(seed)
    net=QuestionScorer(features.shape[1])
    initial=q.sha(b''.join(t.detach().numpy().tobytes() for t in net.parameters()))
    net.to(device)
    net.prepare(features)
    update=torch.optim.AdamW(net.parameters(),lr=.002)
    rng=np.random.default_rng(seed)
    offsets=np.cumsum(lengths)-lengths
    losses=[]
    steps=0
    for epoch in range(epochs):
        total=torch.zeros((),device=device)
        order=rng.permutation(len(y))
        batches=[]
        for j in range(0,len(y),3072):
            block=order[j:j+3072]
            block=block[np.argsort(lengths[block],kind='stable')]
            batches.extend(block[a:a+256] for a in range(0,len(block),256))
        for j in rng.permutation(len(batches)):
            batch=batches[j]
            cols=np.arange(lengths[batch].max())
            valid=cols<lengths[batch,None]
            indices=torch.as_tensor(np.where(valid,offsets[batch,None]+cols,0),device=device)
            ids=torch.as_tensor(batch,device=device)
            mask=torch.as_tensor(valid,device=device)
            logits=net(point[ids],features[indices],mask)
            cost=loss(logits,y[ids],links[indices] if mode=='coordinates' else None)
            update.zero_grad(set_to_none=True)
            cost.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            update.step()
            steps+=1
            total+=cost.detach()*len(batch)
        losses.append(round(total.item()/len(y),6))
        assert np.isfinite(losses[-1])
        print(mode,seed,epoch+1,losses[-1],round(perf_counter()-start,1),flush=True)
        if checkpoint is not None:
            checkpoint(epoch+1,net)
    file=output/f'{mode}-{seed}.npz'
    net.cpu().eval().save(file)
    restored=QuestionScorer.load(file)
    assert all(torch.equal(a,b) for a,b in zip(net.parameters(),restored.parameters(),strict=True))
    return dict(initial=initial,loss=losses,steps=steps,parameters=sum(t.numel() for t in net.parameters()),
                file=file.name,sha256=q.sha(file.read_bytes()),bytes=file.stat().st_size,
                seconds=round(perf_counter()-start,2))


def models():
    report=q.load(HERE/'fit.json')
    assert report['plan']==PLAN and report['training']==q.sha((HERE/'training.json').read_bytes())
    by_mode={}
    for mode in MODES:
        nets=[]
        for s in SEEDS:
            r=report[mode][str(s)]
            path=STORE/r['file']
            assert q.sha(path.read_bytes())==r['sha256']
            nets.append(QuestionScorer.load(path))
        by_mode[mode]=nets
    return by_mode


if __name__=='__main__':
    torch.set_num_threads(1)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    meta=q.load(HERE/'training.json')
    path=STORE/'inputs.npz'
    assert meta['protocol']==PLAN and q.sha(path.read_bytes())==meta['hash']
    with np.load(path,allow_pickle=False) as z:
        lengths=z['lengths']
        point,x,y,b=[z[k] for k in ('points','features','targets','belongs')]
    offsets=np.cumsum(lengths)-lengths
    assert ((0<=y)&(y<lengths)).all() and lengths.sum()==len(x)==len(b)
    assert (b[offsets+y]==np.maximum.reduceat(b,offsets,axis=0)).all()
    assert not b[offsets].any() and np.array_equal(b[offsets+y].any(1),y>0)
    assert len(point)==len(y)==meta['positions'] and np.isfinite(x).all() and np.isfinite(point).all()
    dataset=(*(torch.as_tensor(a,device=device) for a in (point,x,y,b.astype(bool))),lengths)
    report=dict(plan=PLAN,training=q.sha((HERE/'training.json').read_bytes()),
                device=torch.cuda.get_device_name() if device=='cuda' else device)
    for mode in MODES:
        report[mode]={str(seed):fit(dataset,mode,seed) for seed in SEEDS}
    for seed in SEEDS:
        assert len({report[m][str(seed)]['initial'] for m in MODES})==1
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
