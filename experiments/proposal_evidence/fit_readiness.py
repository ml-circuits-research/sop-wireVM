"""Compare decision scores and explicit role evidence with identical training trajectories."""
import json

import numpy as np
import torch
from torch.nn.functional import binary_cross_entropy_with_logits as binary_loss

from elicited import HERE,PLAN,TRAIN,FEATURES,STORE,data,q
from wirevm.tools.proposal_evidence import Readiness

FIT=HERE/'fit.json'
ARMS=('menu','roles')
SEED,BATCH,PASSES=731,256,12


def inputs(device):
    rows=data()
    assert q.sha(FEATURES.read_bytes())==q.load(TRAIN)['features']
    with np.load(FEATURES,allow_pickle=False) as blob:
        x,fields=(torch.from_numpy(blob[k]).to(device) for k in ('context','roles'))
    sizes=torch.tensor([r['roles'] for r in rows])
    assert len(rows)==len(x) and sizes.sum()==len(fields)
    valid=torch.arange(int(sizes.max()))<sizes[:,None]
    mask=valid&torch.tensor([bool(r['comparable']) for r in rows])[:,None]
    indices=(sizes.cumsum(0)-sizes)[:,None]+torch.arange(valid.shape[1])
    indices=indices.masked_fill(~valid,0).to(device)
    expected=torch.tensor([r['correct'] for r in rows],dtype=torch.float32,device=device)
    error=torch.tensor([r['defects'] for r in rows])[:,None]
    correct=((error>>torch.arange(valid.shape[1]))&1)==0
    return x,fields,indices,expected,correct.float().to(device),valid.to(device),mask.to(device)


def fit(arm,bundle):
    torch.manual_seed(SEED)
    x,fields,indices,expected,correct,valid,mask=bundle
    net=Readiness(x.shape[1],fields.shape[1]).to(x.device)
    net.prepare(x,fields)
    optimizer=torch.optim.AdamW(net.parameters(),lr=.002)
    losses=[]
    for _ in range(PASSES):
        loss=torch.zeros(2,device=x.device)
        for b in torch.randperm(len(x)).split(BATCH):
            ix=b.to(x.device)
            logits,parts=net(x[ix],fields[indices[ix]],valid[ix],blind=arm=='menu')
            calls=binary_loss(logits,expected[ix])
            field=(binary_loss(parts,correct[ix],reduction='none')*mask[ix]).sum()/mask[ix].sum().clamp_min(1)
            total=calls if arm=='menu' else calls+field
            optimizer.zero_grad(set_to_none=True)
            total.backward()
            optimizer.step()
            loss+=len(b)*torch.stack((calls.detach(),field.detach()))
        losses.append([round(z,6) for z in (loss/len(x)).tolist()[:1 if arm=='menu' else 2]])
    path=STORE/(arm+'.npz')
    net.cpu().eval().save(path)
    check=Readiness.load(path)
    assert all(torch.equal(t,check.state_dict()[k]) for k,t in net.state_dict().items())
    return dict(sha256=q.sha(path.read_bytes()),bytes=path.stat().st_size,losses=losses,
                parameters=sum(p.numel() for p in net.parameters()))


def heads():
    report=q.load(FIT)
    assert report['design']==PLAN and report['training']==q.sha(TRAIN.read_bytes())
    result=[]
    for arm in ARMS:
        path=STORE/(arm+'.npz')
        assert q.sha(path.read_bytes())==report[arm]['sha256']
        result.append(Readiness.load(path))
    return result


if __name__=='__main__':
    device='cuda' if torch.cuda.is_available() else 'cpu'
    torch.set_num_threads(2)
    bundle=inputs(device)
    report=dict(design=PLAN,training=q.sha(TRAIN.read_bytes()),device=torch.cuda.get_device_name(0)
                if device=='cuda' else device,seed=SEED,batch=BATCH,passes=PASSES)
    for arm in ARMS:
        report[arm]=fit(arm,bundle)
        print(arm,report[arm],flush=True)
    FIT.write_text(json.dumps(report,indent=2)+'\n')
    heads()
