"""Identical downstream network and minibatches for both coding algebras."""
import json,sys,time
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from observations import CACHE,HERE,load,texts,sha
from wirevm.tools import destinations as g
from wirevm.reading import Readings

SEED=82001
DEVICE='cuda' if torch.cuda.is_available() else 'cpu'
BRANCHES=('independent','bound')


class Projection(nn.Module):
    def __init__(self):
        super().__init__()
        self.encode=nn.Sequential(nn.Linear(g.WIDTH*2,128),nn.LayerNorm(128),nn.GELU(),nn.Dropout(.1))
        self.score=nn.Sequential(nn.Linear(516,96),nn.GELU(),nn.Linear(96,1))

    def forward(self,x,desc,index,aux):
        a=self.encode(x)[:,None,:]
        b=self.encode(desc)[index]
        dots=(x[:,None,:]*desc[index]).unflatten(-1,(2,g.WIDTH)).sum(-1)
        z=torch.cat((a.expand_as(b),b,a*b,torch.abs(a-b),aux,dots),-1)
        return self.score(z).squeeze(-1)


def checked():
    r=Readings('rvss')
    ts=sorted(set(t for s in ('train','test') for t in texts(load(s)) if t))
    ref=json.loads((HERE/'syntax.json').read_text())
    assert r.cache_key==ref['reader']
    assert sha(json.dumps([(t,r.known[t]) for t in ts]).encode())==ref['sha']
    return r.known


def tensor(arr):
    return torch.as_tensor(arr,device=DEVICE)


def inputs(data,syntax,bound):
    dim=max(map(len,data['schema'].values()))
    n=len(data['rows'])
    features=np.zeros((n,2*g.WIDTH),np.float32)
    available=np.zeros(n,bool)
    aux=np.zeros((n,dim,2),np.float32)
    ids=np.zeros((n,dim),np.int64)
    desc=[np.zeros(2*g.WIDTH,np.float32)]
    lookup={}
    for s,fields in data['schema'].items():
        lookup[s]=[]
        for k,text in fields.items():
            lookup[s].append(len(desc))
            desc.append(g.descriptor(k,syntax.get(text),bound))
    for i,r in enumerate(data['rows']):
        o=r['obs']
        s=o['service']
        keys=data['schema'][s]
        sop=syntax.get(o['utterance'])
        available[i]=bool(sop)
        ids[i,:len(keys)]=lookup[s]
        features[i],aux[i,:len(keys)]=g.query(sop,keys,o['visible'],bound)
    return tensor(features),tensor(np.asarray(desc)),tensor(ids),tensor(aux),tensor(available)


def fit(branch,data,syntax):
    start=time.monotonic()
    x,d,k,aux,valid=inputs(data,syntax,branch=='bound')
    n=len(x)
    targets=np.zeros(k.shape,np.float32)
    for i,r in enumerate(data['rows']):
        keys=data['schema'][r['obs']['service']]
        targets[i,:len(keys)]=[float(field in r['requested']) for field in keys]
    y=tensor(targets)
    torch.manual_seed(SEED)
    net=Projection().to(DEVICE)
    initial=sha(b''.join(t.detach().cpu().numpy().tobytes() for t in net.parameters()))
    rng=np.random.default_rng(SEED)
    optimizer=torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=.01)
    history=[]
    for epoch in range(12):
        order=rng.permutation(n)
        acc=torch.zeros((),device=DEVICE)
        for j in range(0,n,256):
            idx=tensor(order[j:j+256])
            optimizer.zero_grad(set_to_none=True)
            logits=net(x[idx],d,k[idx],aux[idx])
            mask=(k[idx]>0)&valid[idx,None]
            loss=(F.binary_cross_entropy_with_logits(logits,y[idx],reduction='none')*mask).sum()/mask.sum().clamp(min=1)
            loss.backward()
            optimizer.step()
            acc+=loss.detach()*len(idx)
        history.append(acc.item()/n)
        print(branch,epoch+1,history[-1],round(time.monotonic()-start,1),flush=True)
    params={k:t.detach().cpu().numpy().astype(np.float16) for k,t in net.state_dict().items()}
    path=CACHE/(branch+'.npz')
    np.savez_compressed(path,**params)
    out=dict(initial=initial,loss=history,parameters=sum(t.numel() for t in net.parameters()),
             bytes=path.stat().st_size,sha=sha(path.read_bytes()),seed=SEED)
    (HERE/(branch+'.json')).write_text(json.dumps(out,indent=2)+'\n')


@torch.inference_mode()
def infer(branch,data,syntax):
    x,d,k,aux,valid=inputs(data,syntax,branch=='bound')
    net=Projection()
    path=CACHE/(branch+'.npz')
    assert sha(path.read_bytes())==json.loads((HERE/(branch+'.json')).read_text())['sha']
    with np.load(path,allow_pickle=False) as f:
        net.load_state_dict({key:torch.as_tensor(a,dtype=torch.float32) for key,a in f.items()})
    net=net.to(DEVICE).eval()
    y=torch.cat([net(x[i:i+256],d,k[i:i+256],aux[i:i+256]) for i in range(0,len(x),256)])
    assert torch.isfinite(y).all()
    return ((y>=0)&valid[:,None]&(k>0)).cpu().numpy(),((aux[:,:,1]>0)&valid[:,None]).cpu().numpy()


if __name__=='__main__':
    syntax=checked()
    train=load('train')
    for b in BRANCHES:
        fit(b,train,syntax)
