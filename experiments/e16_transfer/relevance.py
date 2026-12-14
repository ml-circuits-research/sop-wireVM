"""Score generated search branches in VSA space, without answer lookup or a separate language model."""
from pathlib import Path
from hashlib import sha256
import json,gzip,math
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from mine import root,base
from extend import write
from wirevm import assistant

def tower(dim):
    return nn.Sequential(nn.Dropout(.12),nn.Linear(dim,192),nn.SiLU(),nn.Linear(192,96))

@torch.no_grad()
def export(net):
    # A row scale per matrix row, no vocabulary or examples. Biases stay float32.
    parts=[b'VR01']
    for module in net:
        for layer in [module[1],module[3]]:
            w=layer.weight
            scale=w.abs().amax(dim=1).clamp_min(1.e-9)/127
            q=(w/scale[:,None]).round().clamp(-127,127).to(torch.int8)
            for v in [layer.bias,scale,q]:
                parts.append(v.detach().cpu().numpy().tobytes())
            w.copy_(q*scale[:,None])
    path=base/'relevance'/'score.bin.gz'
    path.write_bytes(gzip.compress(b''.join(parts),mtime=0))
    return dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())

def main():
    torch.manual_seed(59)
    device=assistant.DEVICE
    report=json.loads((base/'relevance/vectors.json').read_text())
    assert report['batch_digest']==sha256((root/'batches.json').read_bytes()).hexdigest()
    x,y=[torch.from_numpy(np.load(base/'relevance'/(name+'.npy'))).to(device) for name in ['prompt','reply']]
    n=len(x)
    assert x.shape==(n,3200) and y.shape==(n,2432) and n==report['rows']
    net=nn.ModuleList([tower(3200),tower(2432)]).to(device)
    lr=.0015
    opt=torch.optim.AdamW(net.parameters(),lr=lr,weight_decay=.02,fused=device=='cuda')
    report.update(seed=59,batch=512,scale=12,parameters=sum(p.numel() for p in net.parameters()),loss=[])
    for epoch in range(8):
        opt.param_groups[0]['lr']=lr*(.15+.85*math.cos(epoch*math.pi/16)**2)
        total=torch.zeros((),device=device)
        for ids in torch.randperm(n,device=device).split(512):
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=device=='cuda'):
                left=F.normalize(net[0](x[ids].float()*16).float())
                right=F.normalize(net[1](y[ids].float()*16).float())
                logits=12*(left@right.T)
                labels=torch.arange(len(ids),device=device)
                loss=(F.cross_entropy(logits,labels)+F.cross_entropy(logits.T,labels))*.5
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),2.,error_if_nonfinite=True)
            opt.step()
            total+=loss.detach()*len(ids)
        report['loss'].append(round(float(total)/n,5))
        print(epoch+1,report['loss'][-1],flush=True)
    net.eval()
    report.update(export(net))
    with torch.no_grad():
        a=F.normalize(net[0](x[:8].float()*16))
        b=F.normalize(net[1](y[:8].float()*16))
        write(base/'relevance/check.json',dict(q=x[:8].tolist(),r=y[:8].tolist(),scores=(a@b.T).tolist()))
    write(root/'relevance.json',report)
if __name__=='__main__':main()
