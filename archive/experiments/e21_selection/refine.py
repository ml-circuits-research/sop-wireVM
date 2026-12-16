"""Continue the SODA selector on the same conversation style that wireVSS generates."""
import gzip,hashlib,json,os,sys,time
from pathlib import Path
import torch,numpy as np
from torch import nn
from torch.nn import functional as F
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root.parent/'e17_review'),str(root.parent/'e16_transfer')]
import selector
from selector import Selector,device
from wirevm import assistant,reading
from vectors import extract
from bpe_data import base
work=base.parent/'e21'
initial=base/'rank/selector.bin.gz'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def pairs():
    # Positive pairs from E16 real dialogue and E18 short practice, never evaluation scripts.
    e16=base.parent/'e16/relevance'
    manifest=root.parent/'e16_transfer/batches.json'
    assert json.loads((e16/'vectors.json').read_text())['batch_digest']==digest(manifest)
    sources=json.loads(manifest.read_text())['sources']
    qa=sum(x['aligned_turns'] for k,x in sources.items() if k.startswith('scale-soda-'))
    assert list(sources)[31].startswith('scale-soda-') and not list(sources)[32].startswith('scale-soda-')
    yield tuple(np.load(e16/f'{name}.npy',mmap_mode='r')[:qa] for name in ('prompt','reply'))
    vocab=json.loads((base.parent/'models/vsa-scale/vocab.json').read_text())
    codec=assistant.Codec(reading.declared_schema(),vocab,None,build_book=False)
    for name,d in json.loads((root.parent/'e18_topics/brief.json').read_text())['sources'].items():
        n=0
        for i in range(0,d['batches'],24):
            path=base.parent/'e18/batches'/name/f'{i//24:04d}.pt'
            for batch in torch.load(path,map_location='cpu',weights_only=True):
                part=extract(batch,codec)
                if part:
                    yield part
                    n+=len(part[0])
        assert n==d['aligned_turns']
        print(name,n,flush=True)

@torch.no_grad()
def reload_net():
    net=Selector()
    blob=gzip.decompress(initial.read_bytes())
    assert blob[:4]==b'VS01'
    offset=4
    for layer in net.modules():
        if isinstance(layer,nn.Linear):
            n=layer.out_features
            vals=np.frombuffer(blob,'<f4',count=n*2,offset=offset)
            offset+=8*n
            w=np.frombuffer(blob,'i1',count=layer.weight.numel(),offset=offset)
            offset+=len(w)
            layer.bias.copy_(torch.tensor(vals[:n]))
            layer.weight.copy_(torch.tensor(w.reshape(n,-1)*vals[n:,None]))
    assert offset==len(blob)
    return net.to(device)

def run():
    torch.manual_seed(43)
    work.mkdir(exist_ok=True)
    inp,out=map(np.concatenate,zip(*pairs()))
    # Duplicate responses are positives for the same context, never negatives.
    hashes=np.array([int.from_bytes(hashlib.sha256(row.tobytes()).digest()[:8],'little',signed=True) for row in out])
    x,y,ids=[torch.from_numpy(v).to(device) for v in (inp,out,hashes)]
    net=reload_net()
    net.head.requires_grad_(False)
    opt=torch.optim.AdamW([p for p in net.parameters() if p.requires_grad],lr=.00022,weight_decay=.02,fused=device=='cuda')
    meta=dict(source=digest(initial),seed=43,train=len(inp),responses=len(set(hashes)),parameters=sum(p.numel() for p in net.parameters()),passes=[])
    first=time.monotonic()
    for epoch in range(4):
        net.train()
        loss_sum=0
        for k in torch.randperm(len(x),device=device).split(512):
            opt.zero_grad(set_to_none=True)
            q=net.project(net.context,x[k])
            r=net.project(net.reply,y[k])
            # One column per distinct target, so common responses have no extra negative mass.
            _,indices=np.unique(hashes[k.cpu().numpy()],return_index=True)
            cols=torch.as_tensor(indices,device=device)
            scores=16*(q@r[cols].T)
            target=(ids[k,None]==ids[k[cols]][None,:]).long().argmax(1)
            loss=F.cross_entropy(scores,target)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),2.,error_if_nonfinite=True)
            opt.step()
            loss_sum+=loss.item()*len(k)
        meta['passes'].append(dict(epoch=epoch+1,loss=loss_sum/len(x),seconds=round(time.monotonic()-first,2)))
        print(meta['passes'][-1],flush=True)
    selector.folder=work
    selector.root=root
    flags=torch.zeros((8,1,3),dtype=torch.long,device=device)
    selector.export(net,[None,x,y[:,None],flags,torch.zeros((8,1),device=device)],meta)
if __name__=='__main__':run()
