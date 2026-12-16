"""Fit a tiny shared scorer on unannotated training service outputs alone."""
from collections import Counter
import itertools
import json
from pathlib import Path
import os

import numpy as np
import torch
from torch import nn

from streams import read, sha, key
from wirevm.tools.pair_choice import coordinates, outcomes

HERE = Path(__file__).parent
OUT = Path(os.environ['ND'])


def samples(data):
    used = set()
    for item in data['rows']:
        identifier = key(item)
        obs = item['obs']
        if identifier[0] in used or len(obs['rows']) < 2:
            continue
        rows = obs['rows'][:2]
        if rows[0] == rows[1]:
            continue
        used.add(identifier[0])
        axes = tuple(data['schema'][obs['service']])
        valid = [k for k in axes if all(r.get(k) for r in rows)]
        for size in (1, 2):
            for goals in itertools.combinations(valid, size):
                accepted = outcomes(axes, rows, goals)
                if accepted:
                    yield identifier, axes, rows, goals, accepted


class Choice(nn.Module):
    def __init__(self):
        super().__init__()
        self.encode = nn.Linear(3, 16)
        self.ask = nn.Linear(16, 1, bias=False)
        self.answer = nn.Linear(16, 1)

    def forward(self, x, mask):
        h = torch.relu(self.encode(x))
        h = h.masked_fill(~mask.unsqueeze(-1), 0.)
        score = self.ask(h).squeeze(-1).masked_fill(~mask, -torch.inf)
        return torch.cat((self.answer(h.amax(1)), score), 1)

    def export(self):
        return dict(input=self.encode.weight.detach().numpy().T,
                    bias=self.encode.bias.detach().numpy(),
                    ask=self.ask.weight.detach().numpy()[0],
                    answer=self.answer.weight.detach().numpy()[0],
                    offset=self.answer.bias.detach().numpy()[0])


def fit():
    torch.set_num_threads(1)
    torch.manual_seed(7163)
    data, _, _ = read('train')
    width = max(map(len, data['schema'].values()))
    led, xs, masks, ys = [], [], [], []
    for (dialogue, turn), axes, rows, goals, actions in samples(data):
        k = len(axes)
        x = coordinates(axes, rows, goals)
        y = [a in actions for a in ('', *axes)]
        xs.append(np.pad(x, ((0,width-k),(0,0))))
        masks.append(np.arange(width)<k)
        ys.append(np.pad(y,(0,width-k)))
        led.append((dialogue,turn,' '.join(goals),'answer' if actions==('',) else 'ask',
                    ' '.join(actions)))
    x, mask, y = [torch.from_numpy(np.asarray(a)) for a in (xs,masks,ys)]
    model = Choice()
    optim = torch.optim.Adam(model.parameters(), lr=.01)
    for _ in range(6):
        for ids in torch.randperm(len(x)).split(512):
            logits = model(x[ids], mask[ids])
            loss = (logits.logsumexp(1)-logits.masked_fill(~y[ids], -torch.inf).logsumexp(1)).mean()
            optim.zero_grad()
            loss.backward()
            optim.step()
    weights = model.export()
    path = OUT/'choice.npz'
    np.savez_compressed(path, **weights)
    with torch.no_grad():
        best = model(x,mask).argmax(1)
        correct = int(y.gather(1,best[:,None]).sum())
    report = dict(examples=len(led), dialogues=len({r[0] for r in led}), moves=Counter(r[3] for r in led),
                  parameters=sum(p.numel() for p in model.parameters()), correct=correct,
                  sha256=sha(path.read_bytes()), bytes=path.stat().st_size,
                  ledger=sha(json.dumps(led).encode()))
    (OUT/'training.json').write_text(json.dumps(led))
    (HERE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__ == '__main__':
    fit()
