"""Denoise a single whole-turn point without seeing conversation state or text."""
import math
import torch
from torch import nn
from torch.nn import functional as F


class Denoise(nn.Module):
    def __init__(self,dim,width=512):
        super().__init__()
        self.dim=dim
        self.encoder=nn.Sequential(nn.Linear(dim,width),nn.LayerNorm(width),nn.GELU())
        self.hidden=nn.Sequential(nn.Linear(width,width*2),nn.GELU(),nn.Linear(width*2,width))
        self.decoder=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,dim))

    def forward(self,point):
        h=self.encoder(point)
        return F.normalize(self.decoder(h+self.hidden(h)).float(),dim=-1)*math.sqrt(self.dim)

    def objective(self,clean,corruption="gaussian"):
        direction=F.normalize(clean.float(),dim=-1)
        strength=torch.rand((len(clean),1),device=clean.device)
        if corruption=="gaussian":
            noise=F.normalize(torch.randn_like(direction),dim=-1)
            x=strength*direction+torch.sqrt(1-strength.square())*noise
        elif corruption=="bundle":
            # The coefficient of the distractor is uniform in [0,1). Recover
            # the stronger of two responses, without supplying either at inference.
            other=direction[torch.randperm(len(direction),device=direction.device)]
            x=direction+strength*other
        else:
            raise ValueError(corruption)
        rebuilt=self(F.normalize(x,dim=-1)*math.sqrt(self.dim))
        return 1-F.cosine_similarity(rebuilt,direction).mean()
