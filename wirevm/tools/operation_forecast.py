"""Forecast whether the next observation will make an operation available."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .destinations import WIDTH


class OperationForecast(nn.Module):
    """An action prior from past observations plus a correction from the new one."""

    def __init__(self, width, memory=True):
        super().__init__()
        self.memory = memory
        self.register_buffer('center', torch.zeros(width))
        self.register_buffer('scale', torch.ones(width))
        self.point = nn.Sequential(nn.Linear(2*WIDTH, 64), nn.LayerNorm(64), nn.Tanh())
        self.proposal = nn.Sequential(nn.Linear(width, 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU())
        self.history = nn.GRU(192, 96, batch_first=True)
        self.prior = nn.Linear(96, 3)
        self.context = nn.Sequential(nn.Linear(288, 96), nn.SiLU())
        self.global_score = nn.Linear(96, 2)
        self.operation = nn.Sequential(nn.Linear(160, 64), nn.SiLU(), nn.Linear(64, 1))

    @torch.no_grad()
    def prepare(self, features):
        x = features.asinh()
        self.center.copy_(x.mean(0))
        deviation = x.std(0, correction=0)
        self.scale.copy_(torch.where(deviation > 1e-5, deviation, 1.))

    def step(self, points, features, mask, state=None):
        """Batch, time, option, feature. The forecast for time t uses state through t−1."""
        if not self.memory and state is not None:
            raise ValueError('the current-observation control has no persistent state')
        x = self.proposal((features.asinh()-self.center)/self.scale)
        valid = mask.unsqueeze(-1)
        avg = (x*valid).sum(2) / valid.sum(2).clamp_min(1)
        peak = x.masked_fill(~valid, -torch.inf).amax(2)
        peak = peak.masked_fill(~mask.any(2, keepdim=True), 0.)
        z = torch.cat((self.point(points), avg, peak), -1)
        if self.memory:
            updated, final = self.history(z, state)
            initial = state.transpose(0, 1) if state is not None else torch.zeros_like(updated[:, :1])
            before = torch.cat((initial, updated[:, :-1]), 1)
        else:
            updated = self.history(z.reshape(-1, 1, z.size(-1)))[0].reshape(*z.shape[:2], -1)
            before = torch.zeros_like(updated)
            final = None
        prior = self.prior(before)
        current = self.context(torch.cat((z, updated), -1))
        global_scores = self.global_score(current) + prior[:, :, :2]
        joint = torch.cat((x, current.unsqueeze(2).expand(*x.shape[:3], -1)), -1)
        scores = self.operation(joint).squeeze(-1) + prior[:, :, 2:]
        scores = scores.masked_fill(~(mask & features[..., 0].bool()), -torch.inf)
        return torch.cat((global_scores, scores), -1), prior, final

    @staticmethod
    def loss(scores, prior, target, anticipate):
        posterior = F.cross_entropy(scores.flatten(0, 1), target.flatten())
        if not anticipate:
            return posterior
        expected = F.cross_entropy(prior.flatten(0, 1), target.clamp_max(2).flatten())
        return posterior + expected

    def save(self, path):
        np.savez_compressed(path, memory=self.memory, **{k:v.detach().cpu().numpy()
                                                       for k,v in self.state_dict().items()})

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as weights:
            net = cls(len(weights['center']), bool(weights['memory']))
            net.load_state_dict({k:torch.from_numpy(weights[k]) for k in weights.files if k!='memory'})
        return net.eval()
