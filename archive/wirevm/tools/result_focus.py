"""Forecast a reference among returned alternatives, keeping the underlying records intact."""
from collections import Counter
from functools import lru_cache
import numpy as np
import torch
from .discourse import surface
from .destinations import terms, compatible
from .effects import revealed


@lru_cache(maxsize=32000)
def speech(text,sop):
    tokens=surface(text)
    remaining=Counter(terms(sop)[0])
    words=[]
    for token in tokens:
        if remaining[token]:
            words.append(token)
            remaining[token]-=1
        else:
            words.append(None)
    return tuple(words)


def covers(text,target):
    return bool(target) and any(text[i:i+len(target)]==target for i,t in enumerate(text) if t==target[0])


def frame_features(rows,arguments,before,after):
    """A symmetric comparison across rows. Only the last three inputs expose list position."""
    counts=Counter()
    for row in rows:
        counts.update(row.items())
    args=set(arguments.values())
    n=len(rows)
    features=[]
    literal=False
    groups=[before,after,after[-1:]]
    words=[set().union(*seq) for seq in groups]
    for i,row in enumerate(rows):
        cells=[]
        for key,value in sorted(row.items()):
            if not value:
                continue
            tok=surface(value)
            name=set(surface(key.replace('_',' ')))
            distinct=counts[key,value]<n
            text=[distinct,counts[key,value]/n,value in args,len(tok),len(value),value.isdecimal()]
            for h,(seq,bag) in enumerate(zip(groups,words,strict=True)):
                extent=len(bag.intersection(tok))/max(1,len(set(tok)))
                hit=bool(extent==1 and any(covers(part,tok) for part in seq))
                literal |= distinct and hit and h==1
                text.extend([hit,extent,hit and distinct,extent*distinct,bool(bag&name),hit and bool(bag&name)])
            cells.append(text)
        x=np.asarray(cells,dtype=np.float32) if cells else np.zeros((1,24),np.float32)
        features.append((n,len(row),len(before),len(after),*x.sum(0),*x.max(0),
                         i,i/max(n-1,1),i==0))
    return np.array(features,dtype=np.float32),int(literal)


def frame(prefix):
    """Use the last result and observed user words. Keep visible constraints in the visible control."""
    index=next((j for j in range(len(prefix)-2,0,-2) if prefix[j][2]),None)
    if index is None:
        return None
    text,sop,(_,args,rows)=prefix[index]
    if len(rows)<2:
        return None
    if sop:
        keys=sorted({k for row in rows for k in row})
        rows=compatible(rows,revealed(rows,keys,text),keys)
    if len(rows)<2:
        return None
    earlier=[speech(t,s) for t,s,_ in prefix[:index:2]]
    current=[speech(t,s) for t,s,_ in prefix[index+1::2]]
    return index,rows,frame_features(rows,args,earlier,current)[0]


def hypothesis(prefix,index,row):
    text,sop,(method,args,records)=prefix[index]
    if row not in records:
        raise ValueError('focus outside result set')
    view=list(prefix)
    view[index]=(text,sop,(method,args,[row]))
    return view


class Focus(torch.nn.Module):
    def __init__(self,width):
        super().__init__()
        nn=torch.nn
        self.register_buffer('mean',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        self.register_buffer('use',torch.ones(width))
        self.score=nn.Sequential(nn.Linear(width,48),nn.SiLU(),nn.Linear(48,32),nn.SiLU(),nn.Linear(32,1))

    def prepare(self,x,ordered):
        z=x.asinh()
        self.mean.copy_(z.mean(0))
        self.scale.copy_(z.std(0,correction=0).clamp_min(.001))
        if not ordered:
            self.use[-3:]=0

    def forward(self,x):
        return self.score((x.asinh()-self.mean)/self.scale*self.use).squeeze(-1)

    @torch.inference_mode()
    def pick(self,features):
        values=self(torch.from_numpy(features)).numpy()
        indices=np.flatnonzero(values==values.max())
        return int(indices[0]) if len(indices)==1 else -1

    def save(self,file):
        np.savez_compressed(file,**{k:v.cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,file):
        with np.load(file,allow_pickle=False) as a:
            model=cls(len(a['mean']))
            model.load_state_dict({k:torch.from_numpy(a[k]) for k in a.files})
        return model.eval()
