"""Learn a compact classifier for the opening call and social action in the shared toolVSS menu."""
import numpy as np
import torch, json, io, hashlib
from torch import nn
from mine import ROOT,WORK
from wirevm.tools.moves import SIZE
from time import perf_counter

START=perf_counter()
DEVICE='cuda' if torch.cuda.is_available() else 'cpu'
D=96
torch.manual_seed(51)


class Actions(nn.Module):
    def __init__(self,n):
        super().__init__()
        self.lookup=nn.EmbeddingBag(SIZE,D,mode='sum',padding_idx=0)
        nn.init.normal_(self.lookup.weight,std=.04)
        self.drop=nn.Dropout(.18)
        self.out=nn.Linear(D,n)

    def forward(self,x,w):
        return self.out(self.drop(self.lookup(x,per_sample_weights=w)))


def metrics(logits,y,mask,classes):
    pred=logits[mask].argmax(-1)
    gold=y[mask]
    count=torch.bincount(gold,minlength=len(classes))
    hits=torch.bincount(gold[pred==gold],minlength=len(classes))
    valid=count>0
    return dict(n=int(mask.sum()),exact=int(hits.sum()),macro=round(float((hits[valid]/count[valid]).mean()),4))


def fit():
    train=np.load(WORK/'train.npz')
    dev=np.load(WORK/'dev.npz')
    classes=sorted(set(train['names']))
    def tensors(x):
        labs=[classes.index(t) for t in x['names']]
        td=lambda a,d:torch.as_tensor(a,device=DEVICE,dtype=d)
        return td(x['ids'].astype(np.int32),torch.long),td(x['weights'],torch.float32),td(labs,torch.long),td(x['src'],torch.bool)
    x,w,y,s=tensors(train)
    vx,vw,vy,vs=tensors(dev)
    print(DEVICE,len(y),len(vy),classes,flush=True)
    net=Actions(len(classes)).to(DEVICE)
    optim=torch.optim.AdamW(net.parameters(),lr=.014,weight_decay=.03,fused=DEVICE=='cuda')
    freq=torch.bincount(y).float()
    class_weight=(freq.mean()/freq).pow(.35).clamp(.65,3.5)
    trace=[]
    best=-1.
    for epoch in range(1,13):
        net.train()
        for ids in torch.randperm(len(y),device=DEVICE).split(1024):
            optim.zero_grad(set_to_none=True)
            vals=w[ids]
            pred=net(x[ids],vals)
            loss=nn.functional.cross_entropy(pred,y[ids],weight=class_weight,label_smoothing=.025)
            loss.backward()
            optim.step()
        net.eval()
        with torch.no_grad():
            logits=net(vx,vw)
            a,b=metrics(logits,vy,~vs,classes),metrics(logits,vy,vs,classes)
            score=(a['macro']+b['macro'])/2
            trace.append(dict(epoch=epoch,soda=a,practice=b))
            print(epoch,a,b,round(perf_counter()-START,2),flush=True)
            if score>best:
                best=score
                chosen=epoch
                # Collapse the two linear maps before quantization, one scale per output.
                scores=(net.lookup.weight @ net.out.weight.T).cpu().numpy()
                scales=np.maximum(abs(scores).max(axis=0),1e-8)/127
                packed=np.round(scores/scales).astype(np.int8)
                np.savez_compressed(WORK/'acts.npz',weights=packed,scales=scales,
                                    bias=net.out.bias.cpu().numpy(),names=np.array(classes))
                restored=(packed*scales)[dev['ids']]
                recovered=np.einsum('ijk,ij->ik',restored,dev['weights'].astype(np.float32))+net.out.bias.cpu().numpy()
                change=int((recovered.argmax(-1)!=logits.argmax(-1).cpu().numpy()).sum())
                del restored
    meta=dict(backend=DEVICE,epochs=trace,train_examples=len(y),selected=chosen,quantization_changes=change,
              parameters=sum(p.numel() for p in net.parameters()),seconds=round(perf_counter()-START,2),
              digest=hashlib.sha256((WORK/'acts.npz').read_bytes()).hexdigest())
    (ROOT/'training.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    fit()
