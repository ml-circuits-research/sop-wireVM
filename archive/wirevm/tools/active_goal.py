"""Recognize conversational continuity independently of tool availability."""
from dataclasses import dataclass
import numpy as np
import torch
from torch import nn

from .destinations import WIDTH
from .trajectory import point


class Continuity(nn.Module):
    def __init__(self):
        super().__init__()
        self.encode = nn.Sequential(nn.Linear(2*WIDTH,64),nn.LayerNorm(64),nn.Tanh())
        self.past = nn.GRU(128,64,batch_first=True)
        self.drop = nn.Dropout(.15)
        self.joint = nn.Sequential(nn.Linear(192,96),nn.GELU(),nn.Dropout(.15),nn.Linear(96,1))

    def forward(self,series,points,*,context=True):
        # Each decision holds (preceding system, current user) addresses.
        n = (series[:,:,1]>0).sum(1)
        row = torch.arange(len(n),device=series.device)
        pairs = self.encode(points[series])
        current = pairs[row,n-1,1]
        # The history includes all completed user/system exchanges and excludes current.
        user = pairs[:,:-1,1]
        system = pairs[:,1:,0]
        history = torch.cat((user,system),-1)
        initial = pairs.new_zeros((len(n),1,128))
        prior,_ = self.past(self.drop(torch.cat((initial,history),1)))
        prior = prior[row,n-1]
        if not context:
            prior = torch.zeros_like(prior)
        return self.joint(self.drop(torch.cat((current,prior,prior*current),1))).squeeze(-1)

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as package:
            model = cls()
            model.load_state_dict({k:torch.from_numpy(v) for k,v in package.items()})
        return model.eval()

    @torch.inference_mode()
    def membership(self,sops):
        if len(sops)%2!=1:
            raise ValueError('observed prefix must end with the user')
        vectors = np.stack([point(None),*(point(sop) for sop in sops)])
        steps = torch.arange(len(sops)+1).view(1,-1,2)
        return self(steps,torch.from_numpy(vectors)).sigmoid().item()


@dataclass(frozen=True)
class QuestionDecision:
    destination: object
    field: object
    reachable: bool
    supported: bool

    @property
    def proposed(self):
        return self.field is not None and self.reachable and self.supported


def consider(inspector,continuity,sops,disabled=()):
    """Keep the intended endpoint visible even if execution is unavailable."""
    result = inspector.inspect(sops)
    j = result.method.item()
    if j<0:
        return QuestionDecision(None,None,False,False)
    c = inspector.catalog.methods[j]
    k = result.role.item()
    supported = k>=0 and result.product.item()>=.5 and continuity.membership(sops)>=.5
    return QuestionDecision(c.name,c.required[k] if k>=0 else None,c.service not in disabled,supported)
