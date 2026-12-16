"""Matched training of local movement selectors on recorded operation events."""
import argparse
import json
import time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from prefixes import OUT, HERE, PLAN, SPLITS, VIEWS, SEEDS, sha
from wirevm.tools.trajectory import WIDTH


DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'


class Selector(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.encode = nn.Sequential(nn.Linear(2*WIDTH, 64), nn.LayerNorm(64), nn.Tanh())
        self.memory = nn.GRU(128, 96, batch_first=True)
        self.score = nn.Sequential(nn.Linear(128+96+n+3*64, 96), nn.Tanh(), nn.Linear(96, 1))
        self.dropout = nn.Dropout(.15)

    def forward(self, data, batch, view):
        sequence = data['series'][batch]
        ab = self.encode(data['vectors'][sequence[:, :, :2]])
        a, b = ab.unbind(dim=2)
        if view == 'current':
            a = torch.zeros_like(a)
        pair = self.dropout(torch.cat((a, b), -1))
        state, _ = self.memory(pair)
        state = F.pad(state[:, :-1], (0, 0, 1, 0))
        if view != 'trajectory':
            state = torch.zeros_like(state)
        # The whole menu is embedded once. No trainable labels for local methods.
        frame = sequence[:, :, 2]
        desc = self.encode(data['desc'])[frame]
        previous = torch.cat((pair, self.dropout(state)), -1).unsqueeze(-2)
        x = torch.cat((previous.expand(-1, -1, desc.shape[2], -1),
                       data['contexts'][frame], desc, desc*a.unsqueeze(-2), desc*b.unsqueeze(-2)), -1)
        return self.score(x).squeeze(-1).masked_fill(~data['masks'][frame], -1.e5)


def arrays(split, user_only=False, folder=OUT):
    name = split + ('-user' if user_only else '')
    report = json.loads((folder/(name+'.json')).read_text())
    with np.load(folder/(name+'.npz'), allow_pickle=False) as d:
        values = dict(d)
    assert report['inputs'] == sha(b''.join(bytes.fromhex(sha(v.tobytes())) for v in values.values()))
    data = {k: torch.from_numpy(v).to(DEVICE) for k, v in values.items()}
    if split != 'train':
        assert (data['targets'] == -100).all()
    return data, report


def fit(data, view, seed, destination=OUT):
    torch.manual_seed(seed)
    net = Selector(data['contexts'].shape[-1]).to(DEVICE)
    digest = sha(b''.join(p.detach().cpu().numpy().tobytes() for p in net.parameters()))
    rng = np.random.default_rng(seed)
    optimizer = torch.optim.AdamW(net.parameters(), lr=.002)
    history = []
    t = time.monotonic()
    for _ in range(12):
        permutation = torch.as_tensor(rng.permutation(len(data['series'])), device=DEVICE)
        loss = torch.zeros((), device=DEVICE)
        for batch in permutation.split(256):
            optimizer.zero_grad(set_to_none=True)
            out = net(data, batch, view)
            y = data['targets'][batch].flatten().long()
            err = F.cross_entropy(out.flatten(0, 1), y)
            err.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.)
            optimizer.step()
            loss += err.detach()*(y != -100).sum()
        history.append(round((loss/(data['targets'] != -100).sum()).item(), 6))
    dest = destination/f'{view}-{seed}.npz'
    np.savez_compressed(dest, **{k: v.cpu().numpy() for k, v in net.state_dict().items()})
    results = dict(initial=digest, loss=history, seconds=round(time.monotonic()-t, 2),
                   parameters=sum(p.numel() for p in net.parameters()), bytes=dest.stat().st_size,
                   sha256=sha(dest.read_bytes()))
    print(view, seed, history[0], history[-1], results['seconds'], flush=True)
    return results


def train(views, user_only=False):
    data, info = arrays('train', user_only)
    assert not user_only or views == ['current']
    print(DEVICE, info, flush=True)
    for view in views:
        fits = {s: fit(data, view, s) for s in SEEDS}
        (OUT/(view+'-fit.json')).write_text(json.dumps(
            dict(protocol=PLAN, device=DEVICE, train=info, fits=fits), indent=2)+'\n')


def restore(fits, view, seed, data, folder=OUT):
    path = folder/f'{view}-{seed}.npz'
    assert sha(path.read_bytes()) == fits[view]['fits'][str(seed)]['sha256']
    net = Selector(data['contexts'].shape[-1])
    with np.load(path, allow_pickle=False) as d:
        net.load_state_dict({k: torch.from_numpy(v) for k, v in d.items()})
    return net.eval().to(DEVICE)


@torch.inference_mode()
def predict(net, data, view):
    decisions = []
    for ids in torch.arange(len(data['series']), device=DEVICE).split(256):
        logits = net(data, ids, view)
        active = data['series'][ids, :, 2] != 0
        decisions.append(logits.argmax(-1)[active].cpu().numpy().astype(np.int16))
    return np.concatenate(decisions)


def freeze():
    fits = {v: json.loads((OUT/(v+'-fit.json')).read_text()) for v in VIEWS}
    train, full = arrays('train')
    if fits['current']['train'] != full:
        # Current may have been learned while system utterances were still being read.
        users, meta = arrays('train', True)
        assert meta == fits['current']['train']
        for key in ('contexts', 'masks', 'desc', 'targets'):
            assert torch.equal(train[key], users[key])
        for a, b in zip(train['series'].split(128), users['series'].split(128), strict=True):
            assert torch.equal(a[:, :, 2], b[:, :, 2])
            assert torch.equal(train['vectors'][a[:, :, 1]], users['vectors'][b[:, :, 1]])
        del users
    del train
    for view in VIEWS:
        assert fits[view]['protocol'] == PLAN
        if view != 'current':
            assert fits[view]['train'] == full
        for s, fit_ in fits[view]['fits'].items():
            assert fit_['initial'] == fits['current']['fits'][s]['initial']
    report = dict(protocol=PLAN, fits=fits, held={})
    for split in SPLITS[1:]:
        data, info = arrays(split)
        choices = {}
        for view in VIEWS:
            for seed in SEEDS:
                net = restore(fits, view, seed, data)
                choices[f'{view}_{seed}'] = predict(net, data, view)
                if view == 'trajectory':
                    choices[f'cleared_{seed}'] = predict(net, data, 'exchange')
        assert all(v.shape == (info['decisions'],) for v in choices.values())
        dest = OUT/f'{split}-frozen.npz'
        np.savez_compressed(dest, **choices)
        report['held'][split] = dict(inputs=info, sha256=sha(dest.read_bytes()))
    (HERE/'frozen.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['train', 'freeze'])
    p.add_argument('--views', nargs='+', choices=VIEWS, default=list(VIEWS))
    p.add_argument('--user-only', action='store_true')
    args = p.parse_args()
    if args.mode == 'train':
        train(args.views, args.user_only)
    else:
        freeze()
