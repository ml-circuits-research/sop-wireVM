"""Train on independent decisions, freeze all panels before reading their labels."""
import json
from time import monotonic
import torch
import numpy as np

from parents import HERE,PLAN,OUT,corpus,load,sha,Catalog,observations
from acquisition import HELD
from wirevm.tools.question_value import QuestionValue


def packed(split):
    meta = load(HERE/(split+'.json'))
    path = OUT/(split+'.npz')
    assert meta['protocol']==PLAN and meta['sha256']==sha(path.read_bytes())
    with np.load(path,allow_pickle=False) as pkg:
        return meta,{k:v for k,v in pkg.items()}


def fit_data():
    meta,x = packed('train')
    schema,ds = corpus('train')
    lib = Catalog(schema)
    keys,missing,positive = [],[],[]
    for n,turns in ds:
        at,call = next((j-1,c) for j,(_,c) in enumerate(turns) if c)
        target = lib.indices[call[0]]
        required = lib.methods[target].required
        service = meta['services'].index(call[0][0])+1
        for i in range(0,at+1,2):
            j = len(keys)
            keys.append((n,i))
            missing.append(service)
            role = x['role'][j,0]
            ok = i<at and x['method'][j,0]==target and role>=0 and set(required)<=call[1].keys()
            positive.append(int(ok and observations(turns,i,required,call[1])[role][1]))
            assert x['method'][j,service]!=target
    assert sha(json.dumps(keys).encode())==meta['keys']
    row = np.arange(len(keys))[:,None]
    menu = np.column_stack((np.zeros(len(keys),int),missing))
    valid = x['role'][row,menu]>=0
    labels = np.column_stack((positive,np.zeros(len(positive)))).astype(np.float32)
    assert not labels[~valid].any()
    return x['signals'][row,menu][valid],labels[valid],valid.sum(0).tolist()


def fit():
    data,labels,counts = fit_data()
    torch.manual_seed(3101)
    rng = np.random.default_rng(3101)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    x,y = torch.from_numpy(data).to(device),torch.from_numpy(labels).to(device)
    network = QuestionValue(x.shape[1]).to(device)
    network.mean.copy_(x.mean(0))
    network.scale.copy_(x.std(0).clamp_min(1.e-4))
    optimizer = torch.optim.AdamW(network.parameters(),lr=.002)
    losses = []
    start = monotonic()
    for epoch in range(12):
        total = torch.zeros((),device=device)
        batches = torch.as_tensor(rng.permutation(len(x)),device=device).split(128)
        for ids in batches:
            optimizer.zero_grad(set_to_none=True)
            loss = torch.nn.functional.binary_cross_entropy_with_logits(network(x[ids]),y[ids])
            loss.backward()
            optimizer.step()
            total += loss.detach()*len(ids)
        losses.append(round(total.item()/len(x),6))
        print(epoch+1,losses[-1],flush=True)
    seconds = round(monotonic()-start,3)
    assert np.isfinite(losses).all()
    path = OUT/'question-value.npz'
    np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in network.state_dict().items()})
    model = QuestionValue.load(path)
    assert all(torch.equal(a.cpu(),b) for a,b in zip(network.parameters(),model.parameters(),strict=True))
    return model,dict(protocol=PLAN,seed=3101,device=device,seconds=seconds,params=sum(p.numel() for p in model.parameters()),
                      updates=len(batches)*12,losses=losses,examples=counts,positive=int(labels.sum()),
                      inputs=load(HERE/'train.json')['sha256'],sha256=sha(path.read_bytes()),bytes=path.stat().st_size)


@torch.inference_mode()
def freeze(model,split):
    meta,x = packed(split)
    value = model(torch.from_numpy(x['signals'])).sigmoid().numpy()
    assert np.isfinite(value).all()
    path = OUT/(split+'-scores.npz')
    np.savez(path,**{k:x[k] for k in ('method','role','product')},value=value)
    return dict(source=meta['sha256'],sha256=sha(path.read_bytes()))


if __name__=='__main__':
    torch.set_num_threads(1)
    net,meta = fit()
    meta['held'] = {s:freeze(net,s) for s in HELD}
    (HERE/'fit.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta,flush=True)
