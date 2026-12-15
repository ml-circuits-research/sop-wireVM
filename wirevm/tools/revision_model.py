"""Permutation-equivariant scoring of observed alternatives within a method."""
import torch
from torch import nn


class RevisionModel(nn.Module):
    def __init__(self, width, hidden=64):
        super().__init__()
        self.encode = nn.Sequential(nn.Linear(width,hidden),nn.LayerNorm(hidden),nn.GELU(),
                                    nn.Linear(hidden,hidden),nn.GELU())
        self.compare = nn.Sequential(nn.Linear(3*hidden,hidden),nn.GELU(),nn.Dropout(.1),
                                     nn.Linear(hidden,1))

    def forward(self, features, valid):
        """Axes are call, role, value, feature. Padding never participates in a reduction."""
        encoded = self.encode(features.asinh())
        roles = encoded.masked_fill(~valid[...,None],-1e6).amax(2,keepdim=True)
        common = roles.amax(1,keepdim=True)
        joined = torch.cat((encoded,roles.expand_as(encoded),common.expand_as(encoded)),dim=-1)
        logits = self.compare(joined).squeeze(-1)
        return logits.masked_fill(~valid,-1e8)
