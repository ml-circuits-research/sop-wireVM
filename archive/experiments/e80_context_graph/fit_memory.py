"""Matched, teacher-free conversation batches. Identical histories in all three arms."""
import os,time,json,hashlib,random,sys
import numpy as np
import torch
from torch.nn import functional as F
from data_coqa import HERE,CACHE,digest
from wirevm.tools.evidence_map import EvidenceMap

SEED=80001
ARMS={'current':(False,False),'history':(True,False),'structure':(True,True)}
EPOCHS=8
MAX_CELLS=78000
DEVICE='cuda' if torch.cuda.is_available() else 'cpu'


class Batch:
    def __init__(self,split,syntax,device):
        code=('graph' if syntax else 'tokens')+'-'+split
        meta=json.loads((HERE/(code+'.json')).read_text())
        def array(key):
            a=np.load(CACHE/code/(key+'.npy'),allow_pickle=False)
            if hashlib.sha256(a.data).hexdigest()!=meta['hashes'][key]:
                raise ValueError('rebuild data '+key)
            return a
        self.length=array('length')
        self.doc=torch.from_numpy(array('doc')).to(device)
        self.q=torch.from_numpy(array('q')).to(device)
        self.gold=torch.from_numpy(array('target')).to(device)
        self.device=device

    def batches(self,epoch):
        # Variable-size batching keeps whole conversations together and avoids
        # depending on their source or labels. Shuffle within nearby lengths.
        rng=np.random.default_rng(SEED+epoch)
        d,t,q=self.length.T
        order=np.lexsort((rng.random(len(d)),q//12,d//96,t//6))
        packs=[]
        buf=[]
        n=k=0
        for idx in order.tolist():
            nn,kk=max(n,int(d[idx])),max(k,int(t[idx]))
            if buf and (nn*kk*(len(buf)+1)>MAX_CELLS or len(buf)>=40):
                packs.append(buf)
                n=k=0
                buf=[]
            buf.append(idx)
            n,k=max(n,int(d[idx])),max(k,int(t[idx]))
        if buf:
            packs.append(buf)
        rng.shuffle(packs)
        return packs

    def get(self,ids):
        n,t,k=map(int,self.length[ids].max(axis=0))
        idx=torch.tensor(ids,dtype=torch.long,device=self.device)
        return (self.doc[idx,:n],self.q[idx,:t,:max(k,1)],self.gold[idx,:t].long())


def objective(result,gold):
    action,span,maps=result
    def ce(logits,target):
        z=F.cross_entropy(logits.flatten(0,1),target.flatten(),ignore_index=-1,reduction='sum')
        return z/(target>=0).sum().clamp(min=1)
    # Evidence is set-valued. No single "correct" attention path is imposed.
    indices=torch.arange(span.shape[-2],device=gold.device)
    marked=(indices>=gold[...,3:4])&(indices<=gold[...,4:5])
    mass=(maps*marked).sum(-1)
    annotated=(gold[...,4]>=0)
    evidence=-(torch.log(mass+1e-8)*annotated).sum()/(annotated.sum().clamp(min=1)*len(maps))
    pointer=(ce(span[...,0],gold[...,1])+ce(span[...,1],gold[...,2]))/2
    return (ce(action,gold[...,0])+pointer+evidence)/3


def export(net,path):
    params={k:v.detach().float().cpu().numpy().astype(np.float16) for k,v in net.state_dict().items()}
    np.savez_compressed(path,**params)


def restore(arm,device=DEVICE):
    model=EvidenceMap()
    path=CACHE/(arm+'.npz')
    assert digest(path.read_bytes())==json.loads((HERE/(arm+'.json')).read_text())['sha256']
    with np.load(path,allow_pickle=False) as params:
        model.load_state_dict({k:torch.tensor(a,dtype=torch.float32) for k,a in params.items()})
    return model.eval().to(device)


def fit(arm,profile=False):
    history,structure=ARMS[arm]
    data=Batch('train',structure,DEVICE)
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    net=EvidenceMap().to(DEVICE)
    optimizer=torch.optim.AdamW(net.parameters(),lr=.0025,weight_decay=.01,fused=DEVICE=='cuda')
    print(arm,DEVICE,len(data.batches(0)),'batches/epoch',sum(v.numel() for v in net.parameters()),flush=True)
    losses=[]
    orders=[]
    start=time.monotonic()
    for epoch in range(EPOCHS):
        batches=data.batches(epoch)
        orders.append(digest(json.dumps(batches).encode()))
        total=torch.zeros((),device=DEVICE)
        for i,ids in enumerate(batches):
            doc,q,targets=data.get(ids)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type=DEVICE,dtype=torch.bfloat16,enabled=DEVICE=='cuda'):
                res=net(doc,q,history,structure)
            loss=objective(res,targets)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            optimizer.step()
            total+=loss.detach()
            if (profile and i in (0,5,30)) or (i+1)%300==0:
                print(epoch+1,i+1,round(total.item()/(i+1),5),round(time.monotonic()-start,1),
                      torch.cuda.max_memory_allocated()//(1024**2) if DEVICE=='cuda' else 0,flush=True)
            if profile and i>=30:
                return
        loss=total.item()/len(batches)
        assert np.isfinite(loss)
        losses.append(loss)
        print('epoch',epoch+1,'loss',loss,'seconds',round(time.monotonic()-start,1),flush=True)
        path=CACHE/(arm+'.npz')
        export(net,path)
    report=dict(branch=arm,seed=SEED,epochs=EPOCHS,orders=orders,loss=losses,
                parameters=sum(p.numel() for p in net.parameters()),bytes=path.stat().st_size,sha256=digest(path.read_bytes()))
    (HERE/(arm+'.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    fit(sys.argv[1],'--profile' in sys.argv)
