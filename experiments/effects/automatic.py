"""Fit paired projections on observable changes only. No labeled examples or parent weights."""
from collections import Counter
import json
import os
import sys
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from streams import ROOT, PATH, half, key, orient, read, sha
from train import Projection, SEED, DEVICE, inputs, tensor
from wirevm.tools.destinations import WIDTH
from wirevm.tools.effects import new_coordinates, tokens

ARMS = ('description', 'combined')
REPORT = Path(os.environ.get('EFFECT_REPORT', ROOT))
PACK = ROOT.parents[1]/'models'/'toolVSS'


def batch(data, syntax, profiles, vocab):
    x, d, k, aux, valid = inputs(data, syntax, True)
    views = []
    for r in data['rows']:
        o = r['obs']
        table = profiles[1-half(r)][o['service']]
        views.append(table.features(syntax[o['utterance']], o['visible'], vocab))
    features = np.zeros((*k.shape, views[0].shape[-1]), dtype=np.float32)
    for i, v in enumerate(views):
        features[i, :len(v)] = np.arcsinh(v)
    return x, d, k, aux, valid, tensor(features)


def build(width, large=False, seed=SEED):
    torch.manual_seed(seed)
    net = Projection()
    if large:
        net.encode = nn.Sequential(nn.Linear(WIDTH*2, 768), nn.LayerNorm(768), nn.GELU(), nn.Dropout(.1))
        net.score = nn.Sequential(nn.Linear(4*768+4+width, 384), nn.GELU(), nn.Linear(384, 1))
    else:
        net.score[0] = nn.Linear(net.score[0].in_features + width, 96)
    return net.to(DEVICE)


def fit(arm, tensors, target, vocab, *, seed=SEED):
    x, d, k, aux, valid, local = tensors
    net = build(local.shape[-1], arm == 'large', seed)
    initial = sha(b''.join(t.detach().cpu().numpy().tobytes() for t in net.parameters()))
    context = torch.cat((aux, local if arm != 'description' else torch.zeros_like(local)), dim=-1)
    optimizer = torch.optim.AdamW(net.parameters(), lr=.002, weight_decay=.01)
    rng = np.random.default_rng(SEED)
    losses = []
    for epoch in range(12):
        total = torch.zeros((), device=DEVICE)
        perm = rng.permutation(len(x))
        for i in range(0, len(x), 256):
            batch_ids = tensor(perm[i:i+256])
            optimizer.zero_grad(set_to_none=True)
            logits = net(x[batch_ids], d, k[batch_ids], context[batch_ids])
            mask = (k[batch_ids] > 0) & valid[batch_ids, None]
            loss = (F.binary_cross_entropy_with_logits(logits, target[batch_ids], reduction='none')*mask).sum()/mask.sum().clamp(min=1)
            loss.backward()
            optimizer.step()
            total += loss.detach()*len(batch_ids)
        losses.append(total.item()/len(x))
        print(arm, epoch+1, losses[-1], flush=True)
    params = {k: v.detach().cpu().numpy().astype(np.float16) for k, v in net.state_dict().items()}
    file = PATH/(arm+'.npz')
    np.savez_compressed(file, **params, vocabulary=np.array(vocab))
    return dict(start=initial, loss=losses, parameters=sum(t.numel() for t in net.parameters()),
                sha256=sha(file.read_bytes()), bytes=file.stat().st_size)


def training_set(observations=None):
    data, replies, syntax = observations or read('train')
    rows = data['rows']
    print('Training observations', len(rows), flush=True)
    counts = Counter()
    for r in rows:
        counts.update(sorted(tokens(syntax[r['obs']['utterance']])[0]))
    vocab = tuple(k for k, _ in counts.most_common(80))
    profiles = [orient(data, replies, syntax, side) for side in range(2)]
    tensors = batch(data, syntax, profiles, vocab)
    targets = np.zeros(tuple(tensors[2].shape), np.float32)
    for i, r in enumerate(rows):
        o = r['obs']
        spec = data['schema'][o['service']]
        signal = new_coordinates(o, spec, replies[key(r)])
        targets[i, :len(spec)] = [k in signal for k in spec]
    report = dict(train=len(rows), conversations=len({r['dialogue'] for r in rows}),
                  readable=int(tensors[4].sum()), active=int(targets.any(axis=1).sum()),
                  multiple=int((targets.sum(axis=1)>1).sum()), positives=int(targets.sum()),
                  signals_sha256=sha(targets.tobytes()), protocol=sha((ROOT/'automatic.md').read_bytes()))
    print(report, flush=True)
    return data, tensors, tensor(targets), vocab, report


def train():
    _, tensors, targets, vocab, report = training_set()
    for arm in ARMS:
        report[arm] = fit(arm, tensors, targets, vocab)
    assert report['combined']['start'] == report['description']['start']
    (REPORT/'automatic-fit.json').write_text(json.dumps(report, indent=2)+'\n')


def load(arm, weights=None):
    info = json.loads((REPORT/'automatic-fit.json').read_text())
    assert info['protocol'] == sha((ROOT/'automatic.md').read_bytes())
    file = PATH/(arm+'.npz')
    if not file.exists():
        file = PACK/file.name
    assert sha(file.read_bytes()) == (weights or info[arm])['sha256']
    with np.load(file, allow_pickle=False) as archive:
        state = {k: torch.tensor(archive[k], dtype=torch.float32) for k in archive.files if k != 'vocabulary'}
        dimensions = state['encode.0.weight'].shape[0]
        net = build(state['score.0.weight'].shape[1]-4*dimensions-4, arm == 'large')
        net.load_state_dict(state)
        return tuple(archive['vocabulary'].tolist()), net.eval()


@torch.inference_mode()
def infer(arm, net, tensors, data):
    x, d, k, aux, valid, local = tensors
    context = torch.cat((aux, local if arm != 'description' else torch.zeros_like(local)), dim=-1)
    z = torch.cat([net(x[i:i+256], d, k[i:i+256], context[i:i+256]) for i in range(0, len(x), 256)])
    assert torch.isfinite(z).all()
    flags = ((z >= 0) & (k > 0) & valid[:, None]).cpu().numpy()
    return [[k for k, y in zip(data['schema'][r['obs']['service']], f) if y]
            for r, f in zip(data['rows'], flags, strict=True)]


def propose(split, *, large=None, echo=None):
    data, replies, syntax = read(split)
    supported = orient(data, replies, syntax, 0)
    data['rows'] = [r for r in data['rows'] if half(r)]
    predictions = {}
    tensors = None
    if large and echo:
        raise ValueError('independent comparisons')
    arms = ('combined', 'large') if large else ('combined', 'echo') if echo else ARMS
    for arm in arms:
        vocab, net = load(arm, {'large': large, 'echo': echo}.get(arm))
        if tensors is None:
            tensors = batch(data, syntax, [supported], vocab)
        predictions[arm] = infer(arm, net, tensors, data)
    output = json.dumps(dict(keys=list(map(key, data['rows'])), predictions=predictions),
                        separators=(',', ':')).encode()
    stem = split+('-capacity' if large else '-echo' if echo else '')
    (PATH/(stem+'-automatic.json')).write_bytes(output)
    info = dict(support=len(replies), scored=len(data['rows']), profiles=len(supported), sha256=sha(output))
    print(split, info, flush=True)
    (REPORT/(stem+'-decisions.json')).write_text(json.dumps(info, indent=2)+'\n')


if __name__ == '__main__':
    for task in sys.argv[1:]:
        if task == 'train':
            train()
        elif task in ('dev', 'test'):
            propose(task)
        else:
            raise ValueError(task)
