"""Same trainable parameters and initial weights. Blank only the statement channel in the control."""
from contexts import BASE,SEED,ARMS,load,context,digest,json
import numpy as np


def train(rows,arm,names):
    import torch
    from torch import nn
    torch.set_num_threads(1)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    lookup=nn.EmbeddingBag(context.open_move.BINS,24,mode='mean')
    head=nn.Sequential(nn.Linear(72,48),nn.ReLU(),nn.Linear(48,len(names)))
    params=[*lookup.parameters(),*head.parameters()]
    optim=torch.optim.AdamW(params,lr=0.004)
    labels=torch.tensor([names.index(r[3]) for r,_ in rows])
    rng=np.random.default_rng(SEED)
    losses=[]
    hashes=[]
    use=(arm=='triple')
    for epoch in range(6):
        order=rng.permutation(len(rows))
        hashes.append(digest(order.tobytes()))
        total=0.
        for start in range(0,len(order),256):
            at=order[start:start+256]
            values,offsets=[],[]
            for j in at:
                prior,q,a=rows[j][1]
                for fs in (prior if use else [],q,a):
                    offsets.append(len(values))
                    values.extend(fs)
            x=lookup(torch.tensor(values,dtype=torch.long),torch.tensor(offsets,dtype=torch.long))
            z=head(x.view(-1,72))
            loss=nn.functional.cross_entropy(z,labels[at])
            optim.zero_grad()
            loss.backward()
            optim.step()
            total+=loss.item()*len(at)
        losses.append(total/len(rows))
        print(arm,epoch+1,losses[-1],flush=True)
    out=BASE/(arm+'.npz')
    fp16=lambda w:w.detach().numpy().astype(np.float16)
    np.savez_compressed(out,table=fp16(lookup.weight),hidden=fp16(head[0].weight),output=fp16(head[2].weight),
                        hidden_bias=head[0].bias.detach().numpy(),output_bias=head[2].bias.detach().numpy(),
                        names=np.asarray(names),include_prior=np.array(use))
    return dict(loss=losses,orders=hashes,parameters=sum(p.numel() for p in params),bytes=out.stat().st_size,
                sha=digest(out.read_bytes()))


def main():
    from collections import Counter
    trainset=[(r,v) for r,v in load('train') if r[4]]
    counts=Counter(r[3] for r,v in trainset)
    names=sorted(json.loads((BASE/'inventory.json').read_text())['signs'])
    report={arm:train(trainset,arm,names) for arm in ARMS}
    assert report['pair']['orders']==report['triple']['orders']
    report.update(examples=len(trainset),counts=counts,majority=counts.most_common(1)[0][0])
    node=BASE/'fit.json'
    if node.exists():
        assert json.loads(node.read_text())==report
    node.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
