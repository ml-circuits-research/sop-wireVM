"""Lossless input rows backed by a temporary file and chunked computation of the same field loss."""
import json,math,tempfile
import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint
from wirevm import point_cache as pc

class Window:
    __slots__=('vectors','indices','shape')
    def __init__(self,vectors,indices):
        self.vectors=vectors
        self.indices=np.asarray(indices,dtype=np.int32)
        self.shape=(len(indices),vectors.shape[1])
    def __len__(self):return len(self.indices)
    def __array__(self,dtype=None,copy=None):
        return np.asarray(self.vectors[self.indices],dtype=dtype)

def windows(stream,folder):
    # Keep the compact index from point_cache.pack. Discard the mapping on exit.
    with tempfile.TemporaryFile(dir=folder) as temp:
        layouts=[]
        offset=0
        while prefix:=stream.read(pc.header.size):
            size,n,cut=pc.header.unpack(prefix)
            raw=pc.pa.decompress(stream.read(size),decompressed_size=n,codec='zstd',asbytes=True)
            vectors=memoryview(raw)[cut:]
            count=len(vectors)//(pc.width*2)
            assert count*pc.width*2==len(vectors)
            layouts.append((offset,count,json.loads(raw[:cut])))
            temp.write(vectors)
            offset+=count
        temp.flush()
        data=np.memmap(temp,mode='r',dtype=np.float16,shape=(offset,pc.width))
        for start,n,layout in layouts:
            vectors=data[start:start+n]
            yield [(Window(vectors,indices),[(i,a,s) for i,a,s in labels]) for indices,labels in layout]

def objective(net,batch,book,limit=3072):
    x,rows,columns,actions,sources=batch
    h=net.encode(x.float())
    initial=net.state(h[rows,columns]).unsqueeze(0)
    inputs=F.pad(actions[:,:-1].clamp(min=0),(1,0))
    outputs,_=net.fields(book[inputs],initial)
    valid=actions>=0
    labels=actions[valid]
    def cost(states,targets):
        return F.cross_entropy(net.scores(states,book),targets,reduction='sum')
    if len(labels)<=limit:
        loss=cost(outputs[valid],labels)/len(labels)
    else:
        loss=sum(checkpoint(cost,u,v,use_reentrant=False,preserve_rng_state=False)
                 for u,v in zip(outputs[valid].split(limit),labels.split(limit),strict=True))/len(labels)
    which,field=(sources>=0).nonzero(as_tuple=True)
    if len(which):
        keys=net.source(h)[rows[which]]
        query=net.copy(outputs[which,field])
        scores=(keys*query[:,None]).sum(-1)/math.sqrt(96)
        future=torch.arange(h.shape[1],device=h.device)[None]>columns[which,None]
        loss=loss+.15*F.cross_entropy(scores.masked_fill(future,-1.e4),sources[which,field])
    return loss
