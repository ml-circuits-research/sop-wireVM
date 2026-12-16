"""Additional search score trained on VSA wire channels of consecutive conversational turns."""
import csv,gzip,json,random,time
from hashlib import sha256
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from adjacent import folder,practice,limit,root
from wirevm import corpus,assistant
from wirevm.model import Encoder
from wirevm.sop import parse
from extend import write

device=assistant.DEVICE

class Compatibility(nn.Module):
    def __init__(self):
        super().__init__()
        self.project=nn.Sequential(nn.Linear(384,512),nn.SiLU(),nn.Linear(512,192))
        def head():return nn.Sequential(nn.Linear(192,192),nn.SiLU(),nn.Linear(192,96))
        self.user=head()
        self.answer=head()

    def forward(self,x):
        mask=x.abs().amax(-1,keepdim=True)>0
        wires=self.project(x.float()).float()*mask
        summed=(wires.sum(2)/mask.sum(2).clamp_min(1).sqrt())
        return (F.normalize(self.user(summed[:,0]).float()),F.normalize(self.answer(summed[:,1]).float()))

def held():
    with (root/'wave-10/within.csv').open() as f:
        pairs={r['conversation']:r for r in csv.DictReader(f)}
    book=Encoder(384)
    samples=[]
    for uid,split,ts in corpus.load('soda-spacy-v1'):
        if uid not in pairs:continue
        assert split=='test'
        for suffix in ('a','b'):
            pair=[]
            for k in ('prompt_','reply_'):
                t=ts[int(pairs[uid][k+suffix])]
                values=[]
                for s in t['circuits']:
                    for w in parse(s):
                        atoms=[book.atom('input:'+word) for _,v in w.strings() for word in v.lower().split()]
                        if atoms:
                            v=sum(atoms)
                            values.append(v/max(1,np.linalg.norm(v)/384**.5))
                x=np.zeros((limit,384),dtype='e')
                x[:len(values)]=values[:limit]
                pair.append(x)
            samples.append(pair)
    assert len(samples)==1024
    return torch.tensor(np.asarray(samples),device=device)

def data(names,report):
    vectors=[torch.zeros((1,384),dtype=torch.float16,device=device)]
    pairs=[]
    offset=0
    for name in names:
        with np.load(folder/(name+'.npz')) as d:
            assert json.loads(str(d['meta']))==report[name]
            x=d['vectors']
            y=d['pairs']
            assert np.all(x[0]==0) and y.min()>=0 and y.max()<len(x)
            y[y!=0]+=offset
            offset+=len(x)-1
            vectors.append(torch.from_numpy(x[1:]).to(device))
            pairs.append(torch.from_numpy(y).to(device))
    return torch.cat(vectors),torch.cat(pairs)

@torch.no_grad()
def publish(model,study,n,test):
    clone=Compatibility().to(device)
    clone.load_state_dict(model.state_dict())
    clone.eval()
    bits=[b'VC01']
    for module in (clone.project,clone.user,clone.answer):
        for layer in (module[0],module[2]):
            w=layer.weight
            scale=w.abs().amax(1).clamp_min(1e-8)/127
            q=(w/scale[:,None]).round().clamp(-127,127).to(torch.int8)
            for value in (layer.bias,scale,q):bits.append(value.cpu().numpy().tobytes())
            w.copy_(q*scale[:,None])
    payload=gzip.compress(b''.join(bits),mtime=0)
    (folder/f'score-{n}.bin.gz').write_bytes(payload)
    x,y=clone(test)
    scores=x.reshape(-1,2,96)@y.reshape(-1,2,96).transpose(1,2)
    delta=scores[:,0,0]+scores[:,1,1]-scores[:,0,1]-scores[:,1,0]
    write(folder/f'check-{n}.json',dict(inputs=test[:8].tolist(),scores=(x[:8]@y[:8].T).tolist()))
    row=dict(sources=n,sha256=sha256(payload).hexdigest(),bytes=len(payload),pairs=len(delta),
             preferred=int((delta>0).sum()),ties=int((delta==0).sum()))
    study['snapshots'].append(row)
    print(row,flush=True)
    write(root/'compatibility.json',study)

def main():
    torch.manual_seed(108)
    rng=random.Random(108)
    model=Compatibility().to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.02,fused=device=='cuda')
    test=held()
    study=dict(seed=108,parameters=sum(p.numel() for p in model.parameters()),batch=768,
               temperature=1/16,passes=[],snapshots=[])
    start=time.monotonic()
    previous=0
    for n in (32,64,96,128,145):
        while True:
            report=json.loads((root/'adjacent.json').read_text())
            if f'scale-soda-{n-1:04d}' in report:break
            time.sleep(15)
        block=[f'scale-soda-{i:04d}' for i in range(previous,n)]
        for epoch in range(3 if n==32 else 2):
            rng.shuffle(block)
            # After each new tranche, replay a sample of prior natural turns and social practice.
            names=block+rng.sample([f'scale-soda-{i:04d}' for i in range(previous)],min(previous,6))+list(practice)
            book,pairs=data(names,report)
            lr=(.001 if n==32 else .00055)*(.82**epoch)
            opt.param_groups[0]['lr']=lr
            total=torch.zeros((),device=device)
            for ids in torch.randperm(len(pairs),device=device).split(study['batch']):
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16,enabled=device=='cuda'):
                    q,r=model(book[pairs[ids]])
                    logits=(q@r.T)/study['temperature']
                    labels=torch.arange(len(ids),device=device)
                    loss=(F.cross_entropy(logits,labels)+F.cross_entropy(logits.T,labels))*.5
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(),2.,error_if_nonfinite=True)
                opt.step()
                total+=loss.detach()*len(ids)
            row=dict(sources=n,epoch=epoch+1,loss=round(float(total)/len(pairs),5),lr=lr,
                     pairs=len(pairs),seconds=round(time.monotonic()-start,2))
            print(row,flush=True)
            study['passes'].append(row)
            del book,pairs
        publish(model,study,n,test)
        previous=n

if __name__=='__main__':main()
