"""Question-conditioned source addresses. The only alternative to a quote is null."""
import torch
from torch import nn
from torch.nn import functional as F
from .evidence_map import Observations, Locals


class AddressModel(nn.Module):
    def __init__(self, width=64):
        super().__init__()
        self.read = Observations(width)
        self.speaker = nn.Embedding(2,width)
        self.recency = nn.Embedding(64,width)
        self.query = nn.Sequential(nn.Linear(width,width),nn.GELU(),nn.LayerNorm(width))
        self.reduce = nn.Sequential(nn.Linear(3*width+2,width),nn.GELU(),nn.LayerNorm(width))
        self.blocks = nn.ModuleList(Locals(width) for _ in range(3))
        self.endpoints = nn.Linear(width,2)
        self.none = nn.Linear(2*width,1)
        self.drop = nn.Dropout(.12)

    def forward(self, packed, questions, now):
        words, step = packed[:,:,0],packed[:,:,1]
        mask = words!=0
        recency = (now[:,None]-step).clamp(min=0,max=63)
        x = self.read(packed[:,:,:-1], True) + self.speaker(packed[:,:,-1]) + self.recency(recency)
        q = self.read.word(questions).sum(1)/(questions!=0).sum(1,keepdim=True).clamp(min=1).sqrt()
        q = self.query(self.drop(q))
        equal = (words.unsqueeze(2)==questions.unsqueeze(1)).any(2) & mask
        rank = mask.cumsum(-1)/mask.sum(-1,keepdim=True).clamp(min=1)
        role = q.unsqueeze(1).expand_as(x)
        z = self.reduce(torch.cat((x,role,role*x,equal.unsqueeze(2),rank.unsqueeze(2)),2))
        for layer in self.blocks:
            z = layer(z,mask)
        summary = (z*mask.unsqueeze(2)).sum(1)/mask.sum(-1,keepdim=True).clamp(min=1)
        null = self.none(torch.cat((q,summary),1))
        start, end = self.endpoints(self.drop(z)).unbind(-1)
        valid = ((step.unsqueeze(2)==step.unsqueeze(1)) & mask.unsqueeze(2)).triu()
        spans = (start.unsqueeze(2)+end.unsqueeze(1)).masked_fill(~valid,-1e9)
        return torch.cat((null,spans.flatten(1)),1)


def marginal(scores, pairs, width):
    """Loss of the sum over every matching source location or the single null."""
    valid = pairs[:,:,0] >= 0
    ids = 1 + pairs[:,:,0]*width + pairs[:,:,1]
    match = scores.gather(1,ids.clamp(min=0).long()).masked_fill(~valid,-1e9)
    numerator = torch.where(valid.any(1),torch.logsumexp(match,1),scores[:,0])
    return (torch.logsumexp(scores,1)-numerator).mean()


def select(scores, width):
    """Return the first and last token, with (-1,-1) for insufficient support."""
    probability, address = F.softmax(scores,dim=1).max(1)
    ok = (address>0) & (probability>.5)
    first, last = (address-1)//width,(address-1)%width
    return torch.stack((first,last),dim=1).masked_fill(~ok[:,None],-1)
