"""A shared operation scorer. Each row sees only the observed prefix and public catalog."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .open_catalog import WIDTH


class CatalogModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.project = nn.Sequential(nn.Linear(2*WIDTH,64),nn.LayerNorm(64),nn.Tanh())
        self.history = nn.GRU(128,96,batch_first=True)
        self.dropout = nn.Dropout(.15)
        self.context = nn.Linear(224,96)
        self.method = nn.Linear(64,96,bias=False)
        self.support = nn.Linear(8+7*3,96,bias=False)
        self.score = nn.Linear(96,2)

    def ratings(self,series,points,matches,desc,frames):
        pair = self.project(points[series[:,:,:2]]).flatten(2)
        candidates = self.project(desc)
        state,_ = self.history(self.dropout(pair))
        context = self.context(self.dropout(torch.cat((pair,state),-1)))
        a,b = (matches[series[:,:,k]].float() for k in (0,1))
        local = torch.cat((a,b,(a+b).cumsum(1)),-1).log1p()
        support = self.support(torch.cat((frames[series[:,:,2]],local),-1))
        hidden = context.unsqueeze(2)+self.method(candidates)+support
        return self.score(hidden.tanh()).unbind(-1)

    def forward(self,series,points,matches,desc,frames):
        rank,when = self.ratings(series,points,matches,desc,frames)
        ready = (rank.softmax(-1)*when.sigmoid()).sum(-1)
        return rank,ready

    @staticmethod
    def loss(rank,ready,target,anticipate):
        now,later = target.unbind(-1)
        timing = F.binary_cross_entropy(ready.clamp(1e-6,1-1e-6),now.clamp_min(0).float(),reduction='none')
        if not anticipate:
            later = later.masked_fill(now!=1,-100)
        identity = F.cross_entropy(rank.flatten(0,1),later.flatten(),reduction='sum')
        return ((timing*(now>=0)).sum()/(now>=0).sum().clamp_min(1)
                +identity/(later>=0).sum().clamp_min(1))

    @staticmethod
    def choose(rank,ready):
        best,ids = rank.max(-1)
        tied = (rank==best.unsqueeze(-1)).sum(-1)>1
        return ids.masked_fill(tied,-1), (ready>=.5)&~tied

    @classmethod
    def load(cls,path):
        model = cls()
        with np.load(path,allow_pickle=False) as pkg:
            model.load_state_dict({k:torch.from_numpy(v) for k,v in pkg.items()})
        return model.eval()
