"""Matched-data causal BPE control for the dialogue experiment. Only answer successors incur loss."""
from pathlib import Path
from hashlib import sha256
import argparse,json,math,random,time
import numpy as np
import torch
from torch.nn import functional as F
from bpe_data import root,prev,base,cache,write,size,length
from wirevm import archive,assistant
from wirevm.wirelm import WireLM
device=assistant.DEVICE
params=dict(vocab=size,layers=6,width=384,heads=6,longest=length)
out=base/'models'

def load(name,record):
    with np.load(cache/(name+'.npz')) as f:
        assert json.loads(str(f['meta']))==record
        values,offsets=f['values'],f['offsets']
    assert len(offsets)==record['items']+1 and len(values)==record['tokens']==offsets[-1]
    assert int((values>0).sum())==record['targets']
    for i,j in zip(offsets,offsets[1:]):
        seq=values[i:j]
        start=0
        while start<len(seq)-1:
            stop=min(start+(length if not start else length//2),len(seq)-1)
            begin=max(0,stop-length)
            chunk=seq[begin:stop+1].copy()
            if start>begin:chunk[:start-begin+1]=-np.abs(chunk[:start-begin+1])
            if (chunk[1:]>0).any():yield chunk
            start=stop

def batches(names,records,batch,rng):
    data=[seq for name in names for seq in load(name,records[name])]
    rng.shuffle(data)
    data.sort(key=len)
    steps=list(range(0,len(data),batch))
    rng.shuffle(steps)
    for i in steps:
        items=data[i:i+batch]
        buf=np.full((len(items),len(items[-1])),-1,dtype='i')
        for j,item in enumerate(items):buf[j,:len(item)]=item
        yield buf

def fit(net,opt,names,records,batch,step,rng,lr=None):
    start=time.monotonic()
    loss=torch.zeros((),device=device)
    tokens=steps=0
    for buf in batches(names,records,batch,rng):
        n=int((buf[:,1:]>0).sum())
        step+=1
        steps+=1
        tokens+=n
        opt.param_groups[0]['lr']=lr or .0005*min(step/500,1.,math.sqrt(18000/step))
        seq=torch.from_numpy(buf).to(device)
        x=seq[:,:-1].abs()-1
        y=seq[:,1:]-1
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16,enabled=device=='cuda'):
            h=F.dropout(net.tok(x),.1,training=True)+net.pos(torch.arange(x.shape[1],device=device))
            for block in net.blocks:h=block(h)
            mask=y>=0
            logits=net.head(net.ln(h[mask]))
            err=F.cross_entropy(logits,y[mask].long())
        err.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        loss+=err.detach()*n
        if step%500==0:print('progress',step,tokens,round(float(loss)/tokens,4),flush=True)
    assert tokens==sum(records[name]['targets'] for name in names)
    return dict(steps=steps,step=step,items=sum(records[name]['items'] for name in names),
                targets=tokens,nll=round(float(loss)/tokens,6),seconds=round(time.monotonic()-start,2),batch=batch)

def export(net,tag):
    path=out/(tag+'.zip')
    temp=path.with_suffix('.tmp')
    archive.pack(temp,net,int8=True,architecture='bpe-chat',tokenizer=(cache/'tokenizer.json').read_text(),**params)
    temp.replace(path)
    return dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())

def run(until):
    torch.manual_seed(37)
    rng=random.Random(37)
    torch.set_num_threads(1)
    out.mkdir(parents=True,exist_ok=True)
    plan=json.loads((prev/'train.json').read_text())['planned']
    records=json.loads((root/'bpe-data.json').read_text())
    assert set(plan[:until*4])<=records.keys()
    net=WireLM(**params).to(device)
    opt=torch.optim.AdamW(net.parameters(),lr=.0005,betas=(.9,.98),weight_decay=.04,fused=device=='cuda')
    state=out/'pretrain.pt'
    report=dict(seed=37,parameters=sum(p.numel() for p in net.parameters()),architecture=params,
                tokenizer=sha256((cache/'tokenizer.json').read_bytes()).hexdigest(),episodes=[])
    step=0
    if state.exists():
        data=torch.load(state,weights_only=True,map_location='cpu')
        assert data['report']['tokenizer']==report['tokenizer']
        report=data['report']
        net.load_state_dict(data['model'])
        opt.load_state_dict(data['optimizer'])
        rng.setstate(data['random'])
        torch.set_rng_state(data['rng'])
        if device=='cuda':torch.cuda.set_rng_state(data['cuda'])
        step=report['episodes'][-1]['step']
        del data
    print('training',device,report['parameters'],step,flush=True)
    for i in range(len(report['episodes']),until):
        names=plan[i*4:i*4+4]
        assert names and all(records[n]['tokenizer']==report['tokenizer'] for n in names)
        batch=20 if i<22 else 48
        episode=fit(net,opt,names,records,batch,step,rng)
        step=episode['step']
        episode['sources']=names
        if i+1 in (10,22,39):episode['distribution']=export(net,f'wave-{i+1}')
        report['episodes'].append(episode)
        torch.save(dict(model=net.state_dict(),optimizer=opt.state_dict(),report=report,
                        rng=torch.get_rng_state(),random=rng.getstate(),
                        cuda=torch.cuda.get_rng_state() if device=='cuda' else None),state.with_suffix('.tmp'))
        state.with_suffix('.tmp').replace(state)
        write(root/'bpe-train.json',report)
        print(i+1,episode,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('until',type=int,choices=[10,22,39])
    run(ap.parse_args().until)
