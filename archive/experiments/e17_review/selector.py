"""Learn one scalar score from SODA, with no rating or evaluation input."""
import gzip,io,json,math,time
from hashlib import sha256
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from wirevm import assistant
from bpe_data import root,base,write
device=assistant.DEVICE
folder=base/'rank'

def tower(n):return nn.Sequential(nn.Dropout(.12),nn.Linear(n,288),nn.SiLU(),nn.Linear(288,128))
class Selector(nn.Module):
    def __init__(self):
        super().__init__()
        self.context=tower(3200)
        self.reply=tower(2432)
        self.head=nn.Sequential(nn.Linear(4,32),nn.SiLU(),nn.Linear(32,1))
    def project(self,module,x):return F.normalize(module(x.float()*16).float(),dim=-1)
    def scores(self,q,r,signal):
        cos=(q*r).sum(-1)
        features=torch.stack((cos,torch.tanh(signal[...,0]),signal[...,1],signal[...,2]),-1)
        return self.head(features).squeeze(-1).float()

def training_data():
    meta=[]
    groups=[]
    offset=0
    for i in range(32):
        file=folder/f'rows-{i}.npz'
        while not file.exists():time.sleep(10)
        with np.load(file) as f:
            row=json.loads(str(f['meta']))
            meta.append(row)
            group=f['groups']+offset
            offset+=row['dialogs']
            n=len(group)
            at=f['generated_for']
            g=np.zeros((n,2432),dtype='e')
            g[at]=f['generated']
            gf=np.zeros((n,3),dtype='i')
            gf[at]=f['generated_flags']
            mask=np.zeros(n,dtype=bool)
            mask[at]=True
            group_data=[group,f['q'],f['r'],f['flags'],f['gap'],g,gf,mask]
            groups.append([torch.from_numpy(x).to(device) for x in group_data])
    return meta,[torch.cat(xs) for xs in zip(*groups)]

def objective(net,data,ids):
    group,prompt,answers,flags,margin,g,gflags,gmask=[v[ids] for v in data]
    n=len(ids)
    # Exclude all in-batch same-conversation negatives, including duplicated prompts.
    # A separate paired loss handles verified, genuinely different replies within the dialogue.
    q=net.project(net.context,prompt)
    r=net.project(net.reply,answers)
    similarities=q@r[:,0].T
    diagonal=torch.arange(n,device=device)
    mask=group[:,None]==group[None,:]
    mask.fill_diagonal_(False)
    nce=F.cross_entropy((16*similarities.float()).masked_fill(mask,-torch.inf),diagonal)
    other=(diagonal+1)%n
    candidates=torch.stack([r[:,0],r[:,1],r[other,0],net.project(net.reply,g)],1)
    unrelated=flags[other,0].clone()
    unrelated[:,1]=0
    aux=torch.stack([flags[:,0],flags[:,1],unrelated,gflags],1).float()
    aux[:,:,0]=margin.gather(1,aux[:,:,0].long()).float()
    scores=net.scores(q[:,None,:],candidates,aux)
    scores[:,2]=scores[:,2].masked_fill(group==group[other],-torch.inf)
    scores[:,3]=scores[:,3].masked_fill(~gmask,-torch.inf)
    loss=F.cross_entropy(scores,torch.zeros(n,dtype=torch.long,device=device))
    return loss+nce

@torch.no_grad()
def export(net,data,study):
    bits=[b'VS01']
    for module in [net.context,net.reply,net.head]:
        for layer in module:
            if not isinstance(layer,nn.Linear):continue
            w=layer.weight
            scale=w.abs().amax(1).clamp_min(1e-9)/127
            quant=(w/scale[:,None]).round().clamp(-127,127).to(torch.int8)
            for t in (layer.bias,scale,quant):bits.append(t.cpu().numpy().tobytes())
            w.copy_(quant*scale[:,None])
    payload=gzip.compress(b''.join(bits),mtime=0)
    (folder/'selector.bin.gz').write_bytes(payload)
    net.eval()
    x=data[1][:8].float()
    y=data[2][:8,0].float()
    h=net.project(net.context,x)
    a=net.project(net.reply,y)
    signals=data[3][:8,0].float()
    signals[:,0]=data[4][:8].gather(1,signals[:,0:1].long()).flatten().float()
    scores=net.scores(h[:,None],a[None,:],signals[None,:,:].expand(8,-1,-1))
    write(folder/'selector-check.json',dict(x=x.tolist(),y=y.tolist(),signals=signals.tolist(),scores=scores.tolist()))
    study.update(bytes=len(payload),sha256=sha256(payload).hexdigest())
    write(root/'selector.json',study)

def run():
    torch.manual_seed(519)
    meta,data=training_data()
    n=len(data[0])
    net=Selector().to(device)
    params=sum(p.numel() for p in net.parameters())
    assert 1_000_000<=params<=3_000_000
    report=dict(seed=519,parameters=params,training_pairs=n,conversations=sum(x['dialogs'] for x in meta),
                same_conversation=n,generated=int(data[-1].sum()),sources=meta,passes=[])
    opt=torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=.02,fused=device=='cuda')
    print('rows',n,'parameters',params,flush=True)
    start=time.monotonic()
    for epoch in range(8):
        rate=.002*(.15+.85*math.cos(epoch*math.pi/16)**2)
        opt.param_groups[0]['lr']=rate
        running=torch.zeros((),device=device)
        for ids in torch.randperm(n,device=device).split(512):
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=device=='cuda'):
                loss=objective(net,data,ids)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),2.,error_if_nonfinite=True)
            opt.step()
            running+=loss.detach()*len(ids)
        row=dict(epoch=epoch+1,lr=rate,loss=float(running)/n,seconds=round(time.monotonic()-start,2))
        report['passes'].append(row)
        print(row,flush=True)
    export(net,data,report)
if __name__=='__main__':run()
