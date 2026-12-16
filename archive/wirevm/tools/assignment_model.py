"""Conditional products mixed over possible common observation steps."""
import numpy as np
import torch
from torch import nn


class Assignments(nn.Module):
    def __init__(self,width,hidden=64):
        super().__init__()
        self.encode = nn.Sequential(nn.Linear(width,hidden),nn.LayerNorm(hidden),nn.GELU(),
                                    nn.Linear(hidden,hidden),nn.GELU())
        self.option = nn.Sequential(nn.Linear(3*hidden,hidden),nn.GELU(),nn.Linear(hidden,2))
        self.origin = nn.Sequential(nn.Linear(2*hidden+7,hidden),nn.GELU(),nn.Linear(hidden,1))

    def forward(self,x,valid,h,active,links):
        """Axes are batch, role, value, anchor. Return log p(anchor), log p(value | anchor)."""
        z = self.encode(x.asinh())
        roles = z.masked_fill(~valid.unsqueeze(-1),-1.e8).amax(2,keepdim=True)
        common = roles.amax(1,keepdim=True)
        profile = torch.cat((z,roles.expand_as(z),common.expand_as(z)),-1)
        base,boost = self.option(profile).unbind(-1)
        edges = (links & valid.unsqueeze(-1)).float()
        score = base.unsqueeze(-1) + boost.unsqueeze(-1)*edges
        conditional = score.masked_fill(~valid.unsqueeze(-1),-1.e8).log_softmax(2)
        mass = edges.sum((1,2)).unsqueeze(-1)
        focus = edges.flatten(1,2).transpose(1,2) @ z.flatten(1,2)
        summary = common[:,0].expand(-1,h.size(1),-1)
        point = torch.cat((h.asinh(),mass.log1p(),summary,focus/mass.clamp_min(1)),dim=-1)
        prior = self.origin(point).squeeze(-1).masked_fill(~active,-1.e8).log_softmax(1)
        return prior,conditional

    @staticmethod
    def likelihood(prior,conditional,target):
        """Sum out every role with no target among its options."""
        index = target.clamp_min(0)[:,:,None,None].expand(-1,-1,1,prior.shape[1])
        selected = conditional.gather(2,index).squeeze(2)
        logp = selected.masked_fill((target<0).unsqueeze(2),0.).sum(1)
        return (prior+logp).logsumexp(1)

    @torch.inference_mode()
    def distribution(self,space):
        sizes = space.sizes
        if not sizes:
            return np.ones(1),[]
        slot = np.arange(max(sizes))[None,:]
        valid = slot<np.array(sizes)[:,None]
        ix = (np.cumsum((0,*sizes[:-1]))[:,None]+slot)*valid
        def batch(a):
            return torch.from_numpy(a).unsqueeze(0)
        prior,cond = self(batch(space.x[ix]),batch(valid),batch(space.anchor),
                          torch.ones((1,len(space.anchor)),dtype=torch.bool),batch(space.links[ix]))
        # Convert to float64 before exponentiating and normalize to remove padding and rounding.
        w = prior[0].double().softmax(0).numpy()
        p = cond[0].double().softmax(1).numpy()
        return w,[p[i,:length] for i,length in enumerate(sizes)]

    def save(self,path):
        np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as a:
            hidden,width = a['encode.0.weight'].shape
            model = cls(width,hidden)
            model.load_state_dict({k:torch.from_numpy(a[k]) for k in a.files})
        return model.eval()
