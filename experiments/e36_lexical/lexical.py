"""E36. An additive 16-dimensional residual for each in-inventory SOP literal."""
import math
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from wirevm import assistant as a, archive

BASE = a.DIM + a.ATOM_DIM
WIDTH = 16
MAX_LITERALS = 32


class Codec(a.Codec):
    def __init__(self, schema, vocab, build_book=True):
        super().__init__(schema, vocab, None, build_book=build_book)
        self.rows_by_value = {v:i+1 for i,v in enumerate(vocab)}
        self.start = len(self.symbols)-len(vocab)
        assert all(self.ids[a.STR,v] == self.start+i-1 for v,i in self.rows_by_value.items())

    def point(self, v, texts=()):
        # Sidecar IDs select residuals only. They never enter a learned projection as numbers.
        point = super().point(v, texts)
        if len(texts) > MAX_LITERALS:
            raise ValueError('increase the lossless literal index sidecar')
        result = np.zeros(BASE+2*MAX_LITERALS, dtype=np.float32)
        result[:BASE] = point
        for i, text in enumerate(texts):
            result[BASE+2*i:BASE+2*i+2] = divmod(self.rows_by_value.get(text, 0), 512)
        return result


class Lexical(a.Assistant):
    def __init__(self, n):
        super().__init__(width=384, layers=12, dropout=.05, pure=True)
        self.residual = nn.Parameter(torch.zeros(n, WIDTH))
        self.shared = nn.Parameter(torch.randn(WIDTH, a.ATOM_DIM)/math.sqrt(WIDTH))

    def encode(self, x):
        side = x[..., BASE:].long()
        ids = side[..., ::2]*512 + side[..., 1::2]
        # ID 0 covers padding and literals absent from the shared vocabulary.
        code = F.embedding(ids, F.pad(self.residual, (0, 0, 1, 0)), padding_idx=0).sum(-2)
        norm = (ids!=0).sum(-1, keepdim=True).clamp_min(1).float().sqrt()
        lexical = x[..., a.DIM:BASE] + (code/norm) @ self.shared
        return super().encode(torch.cat((x[..., :a.DIM], lexical), dim=-1))

    def book(self, fixed):
        n = len(self.residual)
        return torch.cat((fixed[:-n], fixed[-n:] + self.residual @ self.shared))


def load(tag):
    from prior import work
    cfg, state = archive.unpack(work/tag/'assistant.zip')
    assert cfg['architecture'] in ('assistant-v1','wire-lexical-v1')
    learned = cfg['architecture']=='wire-lexical-v1'
    if learned:
        codec = Codec(cfg['schema'], cfg['vocab'])
        net = Lexical(len(codec.vocab))
    else:
        codec = a.Codec(cfg['schema'], cfg['vocab'], None)
        net = a.Assistant(width=384, layers=12, pure=True)
    net.load_state_dict(state)
    net.to(a.DEVICE).eval()
    if learned:
        with torch.no_grad():
            codec.book = net.book(codec.book)
    return codec, net
