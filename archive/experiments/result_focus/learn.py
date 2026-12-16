"""Learn focus by matching later actions to previously observable result rows."""
from pathlib import Path
import json
from multiprocessing import get_context
import os
import numpy as np
import torch
from hidden import q
from wirevm.tools.result_focus import Focus,speech,frame_features

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['FDATA'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
WEIGHTS=('semantic','ordered')
SEED=731


def link(call,later):
    _,args,rows=call
    remaining=set(range(len(rows)))
    for value in set(later[1].values())-set(args.values()):
        matches={i for i,row in enumerate(rows) if value in row.values()}
        if matches and len(matches)<len(rows):
            remaining &= matches
    return next(iter(remaining)) if len(remaining)==1 else -1


def examples(series):
    uid,turns=series
    previous=None
    items=[]
    for j,(text,call) in enumerate(turns):
        if not call:
            continue
        if previous is not None:
            step,past=previous
            rows=past[2]
            if len(rows)>1:
                y=link(past,call)
                if y>=0:
                    def words(k):
                        word=turns[k][0]
                        return speech(word,syntax[word])
                    before=[words(k) for k in range(0,step,2)]
                    after=[words(k) for k in range(step+1,j,2)]
                    system=[words(k) for k in range(step,j,2)]
                    cases=[frame_features(rows,past[1],before,v) for v in ([],after,system)]
                    items.append((uid,step,j,y,cases))
        previous=(j,call)
    return items


def load(split):
    global syntax
    _,ds=q.source(split)
    syntax,info=q.f.read(ds)
    assert info==q.load(HERE.parent/'first_operation'/(split+'.json'))['readings']
    with get_context('fork').Pool(12) as pool:
        return [r for group in pool.imap(examples,ds,chunksize=6) for r in group]


def trained():
    meta=q.load(HERE/'fit.json')
    assert meta['protocol']==PLAN
    for label in WEIGHTS:
        file=STORE/(label+'.npz')
        assert q.sha(file.read_bytes())==meta[label]['sha256']
        yield Focus.load(file)


def train(x,lengths,y,ordered):
    torch.manual_seed(SEED)
    model=Focus(x.shape[1])
    device='cuda' if torch.cuda.is_available() else 'cpu'
    model.prepare(x,ordered)
    model.to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.002)
    cols=torch.arange(int(lengths.max()))
    mask=cols[None,:]<lengths[:,None]
    index=((lengths.cumsum(0)-lengths)[:,None]+cols[None,:]).masked_fill(~mask,0)
    x,index,mask,y=[v.to(device) for v in (x,index,mask,y)]
    losses=[]
    for epoch in range(12):
        total=torch.zeros((),device=device)
        for batch in torch.randperm(len(index)).split(256):
            b=batch.to(device)
            score=model(x[index[b]]).masked_fill(~mask[b],-torch.inf)
            loss=torch.nn.functional.cross_entropy(score,y[b])
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            total+=loss.detach()*len(batch)
        losses.append(round(total.item()/len(index),6))
    assert np.isfinite(losses).all()
    return model.cpu().eval(),losses,device


if __name__=='__main__':
    torch.set_num_threads(2)
    samples=load('train')
    assert len(samples)==8138 and sum(r[3]==0 for r in samples)==4772
    a=[item[0] for *_,views in samples for item in views[:2]]
    x=torch.from_numpy(np.concatenate(a))
    lengths=torch.tensor([len(arr) for arr in a])
    y=torch.tensor([i for _,_,_,k,_ in samples for i in (k,k)])
    result=dict(protocol=PLAN,seed=SEED,links=len(samples),first=int((y==0).sum()//2),positions=len(y),
                features=q.sha(x.numpy().tobytes()),width=x.shape[1])
    for k,label in enumerate(WEIGHTS):
        model,losses,device=train(x,lengths,y,bool(k))
        file=STORE/(label+'.npz')
        model.save(file)
        assert all(torch.equal(a,b) for a,b in zip(model.state_dict().values(),Focus.load(file).state_dict().values(),strict=True))
        result[label]=dict(parameters=sum(p.numel() for p in model.parameters()),bytes=file.stat().st_size,
                           sha256=q.sha(file.read_bytes()),losses=losses,device=device)
        print(label,result[label],flush=True)
    (HERE/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
