"""Training inputs for a searchVSS relevance score. Reuse cached point batches without re-reading text."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys,os
import numpy as np
import torch
from wirevm import assistant,reading
from mine import root,base
from extend import write

DIM=assistant.DIM
LEX=assistant.ATOM_DIM
WIDTH=DIM+LEX
def unit(x):
    return x/max(1.e-6,np.linalg.norm(x))

def summarize(points):
    values=points.sum(axis=0,dtype=np.float32)
    return np.concatenate((.5*unit(values[:DIM]),unit(values[DIM:])))

def extract(group,codec):
    x,rows,cols,actions,sources,br,bc,targets=group
    users=torch.tensor(codec.control('role:user'),dtype=x.dtype)
    assistants=torch.tensor(codec.control('role:assistant'),dtype=x.dtype)
    start_user=(x[:,:,:32]==users[:32]).all(-1)
    start_bot=(x[:,:,:32]==assistants[:32]).all(-1)
    assert (x[start_user]==users).all() and (x[start_bot]==assistants).all()
    stop=(actions[:,0]==codec.ids[assistant.TURN])
    ends=dict(zip(zip(rows[stop].tolist(),cols[stop].tolist()),[1]*int(stop.sum())))
    prefixes=set(zip(br.tolist(),bc.tolist()))
    a=x.numpy()
    inputs=[]
    outputs=[]
    for b in range(len(x)):
        us=np.flatnonzero(start_user[b].numpy())
        bots=np.flatnonzero(start_bot[b].numpy())
        assert len(us)==len(bots) and np.all(us<bots)
        last=np.zeros(2*LEX,dtype='f')
        for i,(u,t) in enumerate(zip(us,bots)):
            # Include end:sentence in each bundle. Omit the role and turn markers.
            end=(us[i+1]-2 if i+1<len(us) else len(x[b])-1)
            if i+1==len(us):
                # Unpadded end of this sample is the column predicting end:turn.
                end=max(c for batch,c in ends if batch==b)
            assert np.array_equal(a[b,t-1],codec.control('end:turn').astype('e'))
            assert np.array_equal(a[b,end],codec.control('end:sentence').astype('e'))
            prompt=summarize(a[b,u+1:t-1])
            answer=summarize(a[b,t+1:end+1])
            if (b,t) in prefixes:
                assert (b,end) in ends
                inputs.append(np.concatenate((prompt,last)))
                outputs.append(answer)
            last=.3*last+.4*np.concatenate((prompt[DIM:],answer[DIM:]))
    if not inputs:
        assert len(br)==0
        return
    assert len(inputs)==len(br)
    assert np.allclose(np.stack(outputs)[:,DIM:],targets.numpy(),atol=1.e-4)
    return np.stack(inputs).astype('e'),np.stack(outputs).astype('e')

if __name__=='__main__':
    torch.set_num_threads(1)
    data=json.loads((root/'batches.json').read_text())
    codec=assistant.Codec(reading.declared_schema(),json.loads((base.parent/'models/vsa-scale/vocab.json').read_text()),None,build_book=False)
    total=sum(r['aligned_turns'] for r in data['sources'].values())
    cache=base/'relevance'
    cache.mkdir(exist_ok=True)
    q=np.lib.format.open_memmap(cache/'prompt.npy',mode='w+',dtype='e',shape=(total,WIDTH+2*LEX))
    r=np.lib.format.open_memmap(cache/'reply.npy',mode='w+',dtype='e',shape=(total,WIDTH))
    first=0
    for name,d in data['sources'].items():
        start=first
        for i in range(0,d['batches'],24):
            path=base/'batches'/name/f'{i//24:04d}.pt'
            for group in torch.load(path,map_location='cpu',weights_only=True):
                item=extract(group,codec)
                if item is None:continue
                x,y=item
                q[first:first+len(x)]=x
                r[first:first+len(x)]=y
                first+=len(x)
        assert first-start==d['aligned_turns']
        print(name,first,flush=True)
    assert first==total
    q.flush();r.flush()
    write(cache/'vectors.json',dict(rows=first,inputs=q.shape[1],outputs=r.shape[1],batch_digest=sha256((root/'batches.json').read_bytes()).hexdigest()))
