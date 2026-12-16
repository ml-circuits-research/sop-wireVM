"""Compare supported next disclosures against abstention. No utterance or external action."""
from dataclasses import dataclass
import numpy as np
import torch
from torch import nn

from .disclosure import Orientation, overlaps


@dataclass(frozen=True)
class Opportunity:
    method: torch.Tensor
    role: torch.Tensor
    product: torch.Tensor
    signals: torch.Tensor


def availability(methods,disabled):
    """The public index does not change with the availability of a service."""
    return torch.tensor([[c.service not in missing for c in methods] for missing in disabled])


def movement(rank,when,enabled):
    if enabled.ndim!=2 or not enabled.any(1).all():
        raise ValueError('each panel must expose at least one operation')
    masked = rank[:,None,:].masked_fill(~enabled[None,:,:],-torch.inf)
    prob = masked.softmax(-1)
    best,ids = prob.max(2)
    ready = (prob*when[:,None,:].sigmoid()).sum(-1)
    gap = best-prob.scatter(2,ids[:,:,None],0.).amax(-1)
    uncertainty = -(prob*prob.clamp_min(1e-12).log()).sum(2)
    return ids,best,gap,uncertainty,ready


class QuestionEvidence(Orientation):
    """Compute the same candidate in the complete and restricted action spaces."""
    @torch.inference_mode()
    def survey(self,sops,series,points,matches,enabled):
        # A padded batch contains prefixes before entry. Each row is cut at the user.
        length = (series[:,:,1]!=0).sum(1)
        if not (length>0).all() or series[:,:,2].any():
            raise ValueError('expected prefixes before the first observed operation')
        if [len(s) for s in sops]!=(2*length-1).tolist():
            raise ValueError('prefix length does not agree with the readings')
        a = torch.arange(len(length))
        step = length-1
        desc = torch.from_numpy(self.catalog.desc)
        frames = torch.from_numpy(self.catalog.frames)
        raw = self.destinations.ratings(series,points,matches,desc,frames)
        rank,when = (item[a,step] for item in raw)
        choice,best,gap,uncertainty,ready = movement(rank,when,enabled)
        # Across service removals the same top method often survives. Evaluate it once.
        cases,inverse = np.unique((choice+len(self.catalog.methods)*a[:,None]).numpy(),
                                  return_inverse=True)
        rows,methods = divmod(cases,len(self.catalog.methods))
        ids = self.ids[methods]
        links = torch.tensor([overlaps(sops[j],options,self.tokens)
                              for j,options in zip(rows,ids,strict=True)],dtype=torch.float32)
        last = series[a,step,1]
        latest = points[last]
        earlier = series[:,:,1].clone()
        earlier[a,step] = 0
        history = torch.stack((latest,points[earlier].sum(1),points[series[:,:,0]].sum(1)),1)
        history /= history.norm(dim=-1,keepdim=True).clamp_min(1.)
        att = torch.from_numpy(self.info[ids])
        score = self.disclosure(torch.from_numpy(self.desc[ids]),att,step[rows],history[rows],links,
                                context=True)
        mask = torch.from_numpy(ids>0)
        selected = self.disclosure.pick(score,mask)
        safe = selected.clamp_min(0)
        grid = torch.arange(len(cases))
        prev,nxt = score.sigmoid().unbind(2)
        strongest = nxt[grid,safe]
        count = mask.sum(1).clamp_min(1)
        others = (nxt*mask).scatter(1,safe[:,None],0.).amax(1)
        support = matches[series[:,:,0]].float()+matches[series[:,:,1]].float()
        lexical = support.sum(1)[rows,methods].log1p()
        recent = matches[last].float()[rows,methods].log1p()
        quantities = torch.stack((prev[grid,safe],strongest,strongest-others,
                                  (prev*mask).sum(1)/count,(nxt*mask).sum(1)/count,
                                  step[rows].float().log1p()),1)
        details = torch.cat((quantities,att[grid,safe],links[grid,safe].log1p(),lexical,recent),1)
        view = torch.from_numpy(inverse.reshape(choice.shape))
        core = torch.stack((best,gap,uncertainty,ready,when[a[:,None],choice].sigmoid(),
                            rank[a[:,None],choice]),2)
        inputs = torch.cat((core,details[view]),2)
        role = selected[view].masked_fill((gap<=0)|(ready>=.5),-1)
        product = best*(1-ready)*strongest[view]
        return Opportunity(choice.masked_fill(gap<=0,-1),role,product,inputs)

    def inspect(self,sops,disabled=()):
        """One CPU prefix. The caller supplies observed syntax, never a future turn."""
        if len(sops)%2!=1:
            raise ValueError('the final observation must be a user message')
        points,hits = zip(*(self.catalog.encode(sop) for sop in sops))
        pts = torch.from_numpy(np.vstack([np.zeros_like(points[0]),*points]))
        matches = torch.from_numpy(np.stack([self.catalog.empty,*hits]).astype(np.float16))
        rows = torch.tensor([[[i,i+1,0] for i in range(0,len(sops),2)]])
        enabled = availability(self.catalog.methods,[disabled])
        return self.survey([sops],rows,pts,matches,enabled)


class QuestionValue(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.register_buffer('mean',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        self.model = nn.Sequential(nn.Linear(width,48),nn.GELU(),nn.Linear(48,24),nn.GELU(),nn.Linear(24,1))

    def forward(self,inputs):
        return self.model((inputs-self.mean)/self.scale).squeeze(-1)

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as data:
            model = cls(len(data['mean']))
            model.load_state_dict({k:torch.from_numpy(v) for k,v in data.items()})
        return model.eval()

    @torch.inference_mode()
    def retain(self,opportunity):
        return (opportunity.role>=0) & (self(opportunity.signals)>=0)
