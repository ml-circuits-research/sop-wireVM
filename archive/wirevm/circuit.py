"""Predict one continuous VSA point per complete reply from prior turn points."""
import math

import torch
from torch import nn
from torch.nn import functional as F

from .wirelm import Block


class CircuitVSS(nn.Module):
    """The public prediction interface only accepts *past* turns and their speaker IDs."""

    def __init__(self, dim=8192, width=512, layers=6, context=128, dropout=.1):
        super().__init__()
        self.dim, self.context = dim, context
        self.proj = nn.Linear(dim, width)
        self.role = nn.Embedding(4, width)
        self.position = nn.Embedding(context, width)
        for embedding in (self.role, self.position):
            nn.init.normal_(embedding.weight, std=.05)
        self.drop = nn.Dropout(dropout)
        self.blocks = nn.Sequential(*(Block(width, width//64) for _ in range(layers)),
                                    nn.LayerNorm(width))
        self.out = nn.Linear(width, dim)

    def history(self, past, roles):
        if past.ndim != 3 or past.shape[-1] != self.dim or past.shape[:2] != roles.shape:
            raise ValueError('expected one speaker per point')
        # Position 0 represents an empty conversation. A query at t can only see turns < t.
        n = past.shape[1] + 1
        if n > self.context:
            raise ValueError('context overflow')
        pos = self.position(torch.arange(n, device=past.device))
        speakers = self.role(F.pad(roles.long(), (1, 0), value=3))
        x = F.pad(self.proj(self.drop(past)), (0, 0, 1, 0))
        return self.blocks(x + pos + speakers)

    def direction(self, h):
        return F.normalize(self.out(h).float(), dim=-1) * math.sqrt(self.dim)

    def forward(self, past, roles):
        return self.direction(self.history(past, roles)[:, -1])

    def supervised(self, points, roles, ids):
        # Teacher forcing happens only at whole-turn boundaries. No target field is a feature.
        h = self.history(points[:, :-1], roles[:, :-1])
        return self.direction(h[ids]), points[ids]
