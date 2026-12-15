"""Paired fit from observable signals and frozen per-turn decisions, without references."""
import json
import sys
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import automatic as a
from repeats import SPLITS, SEEDS, OUT as PAIRED
from streams import ROOT, PATH, key, half, sha, orient, read
from wirevm.tools.effects import boolean_anchors, boolean_echo, new_coordinates
from wirevm.tools.mention_links import Links, PUBLIC, WIDTH

OUT = PATH/'links'
VARIANTS = ('public', 'linked')
ARMS = ('boolean', 'public', 'linked', 'cue')
PROTOCOL = sha((ROOT/'links.md').read_bytes())


def prepare(split, vocab, *, isolate=False):
    data, replies, syntax = read(split)
    if isolate:
        from streams import attributable
        replies, separated = attributable(split, replies)
        print(split, 'isolated', separated, 'of', len(replies), flush=True)
    train = split == 'train'
    schemas = data['schema']
    owners = boolean_anchors(schemas)
    sides = (0, 1) if train else (0,)
    old = [orient(data, replies, syntax, side) for side in sides]
    links = [{s: Links(fields, owners[s]) for s, fields in schemas.items()} for _ in sides]
    for r in data['rows']:
        if train or not half(r):
            o = r['obs']
            links[half(r)][o['service']].observe(syntax[o['utterance']], o, replies[key(r)])
    if not train:
        data['rows'] = [r for r in data['rows'] if half(r)]
        assert not set(map(key, data['rows'])).intersection(replies)
    x, d, k, aux, valid, local = a.batch(data, syntax, old, vocab)
    context = torch.cat((aux, local), dim=-1)
    targets = np.zeros(k.shape, np.float32)
    hints = []
    raw = []
    offsets = [0]
    for i, r in enumerate(data['rows']):
        o = r['obs']
        service = o['service']
        fields = schemas[service]
        link = links[1-half(r)][service]
        sop = syntax[o['utterance']]
        values = link.features(sop).transpose(1,0,2)
        offsets.append(offsets[-1]+len(values))
        raw.append(values)
        if train:
            reply = replies[key(r)]
            observed = new_coordinates(o, fields, reply) | boolean_echo(o, fields, reply, owners[service])
            targets[i,:len(fields)] = [float(f in observed) for f in fields]
        else:
            hints.append(sorted(boolean_echo(o, fields, o['utterance'], owners[service])))
    # Ragged on the mention dimension. No truncation even on the longest question.
    flat = np.zeros((offsets[-1], k.shape[1], WIDTH), np.float32)
    for off, values in zip(offsets, raw):
        flat[off:off+len(values),:values.shape[1]] = values
    length = np.diff(offsets)
    pos = np.arange(max(length))[None,:]
    idx = np.where(pos < length[:,None], np.array(offsets[:-1])[:,None]+pos, -1)
    print(split, 'turns', len(raw), 'mentions or null', len(flat), 'max', max(length), flush=True)
    if train and not isolate:
        assert sha(targets.tobytes()) == '0204894a0c8ae5a88866a86b1e8734df44aab0ccd4f1438104237078d37e50f2'
    return (x, d, k, context, valid, a.tensor(flat), a.tensor(idx), length), a.tensor(targets), data, hints


class Binding(nn.Module):
    def __init__(self, width, seed):
        super().__init__()
        self.base = a.build(width+16, seed=seed)
        self.links = nn.Sequential(nn.Linear(WIDTH, 32), nn.GELU(), nn.Linear(32, 16), nn.GELU())

    def forward(self, batch, ids, arm):
        x, d, k, context, valid, flat, idx, lengths = batch
        ii = a.tensor(ids)
        pointers = idx[ii, :max(lengths[ids])]
        cues = flat[pointers]
        if arm == 'public':
            cues[..., PUBLIC:] = 0
        linked = self.links(cues).masked_fill_((pointers < 0)[...,None,None], -torch.inf).amax(dim=1)
        pair = torch.cat((context[ii], linked), dim=-1)
        return self.base(x[ii], d, k[ii], pair), (k[ii] > 0) & valid[ii,None]


def model(batch, seed):
    return Binding(batch[3].shape[-1]-2, seed).to(a.DEVICE)


def weight_file(arm, seed, folder=OUT):
    return folder/f'{arm}-{seed}.npz'


def fit(arm, batch, target, seed, folder=OUT):
    net = model(batch, seed)
    initial = sha(b''.join(t.detach().cpu().numpy().tobytes() for t in net.parameters()))
    optimizer = torch.optim.AdamW(net.parameters(), lr=.002)
    rng = np.random.default_rng(a.SEED)
    losses = []
    for epoch in range(12):
        total = torch.zeros((), device=a.DEVICE)
        perm = rng.permutation(len(target))
        for i in range(0,len(perm),256):
            ids = perm[i:i+256]
            optimizer.zero_grad(set_to_none=True)
            logits, mask = net(batch, ids, arm)
            loss = (F.binary_cross_entropy_with_logits(
                logits, target[a.tensor(ids)], reduction='none')*mask).sum()/mask.sum().clamp(min=1)
            loss.backward()
            optimizer.step()
            total += loss.detach()*len(ids)
        losses.append(total.item()/len(perm))
    file = weight_file(arm, seed, folder)
    np.savez_compressed(file, **{k:v.detach().cpu().numpy().astype(np.float16)
                                 for k,v in net.state_dict().items()})
    print(seed, arm, losses[0], losses[-1], flush=True)
    return dict(start=initial, loss=losses, parameters=sum(t.numel() for t in net.parameters()),
                sha256=sha(file.read_bytes()), bytes=file.stat().st_size)


def vocabulary():
    fit = json.loads((PAIRED/'fit.json').read_text())['fits'][str(SEEDS[0])]['boolean']
    return a.load('boolean-'+str(SEEDS[0]), fit)[0]


def train():
    vocab = vocabulary()
    batch, y, _, _ = prepare('train', vocab)
    stats = {}
    for seed in SEEDS:
        stats[seed] = {arm: fit(arm, batch, y, seed) for arm in VARIANTS}
        assert len({v['start'] for v in stats[seed].values()}) == 1
        (OUT/'fit.json').write_text(json.dumps(dict(plan=PROTOCOL, fits=stats), indent=2)+'\n')


@torch.inference_mode()
def infer(arm, batch, data, seed, folder, expected):
    rows = data['rows']
    file = weight_file(arm, seed, folder)
    assert sha(file.read_bytes()) == expected['sha256']
    net = model(batch, seed)
    with np.load(file, allow_pickle=False) as weights:
        net.load_state_dict({k:torch.as_tensor(v, dtype=torch.float32) for k,v in weights.items()})
    net.eval()
    active = []
    for i in range(0,len(rows),256):
        logits, mask = net(batch, np.arange(i, min(i+256,len(rows))), arm)
        assert torch.isfinite(logits).all()
        active.extend(((logits >= 0)&mask).cpu().tolist())
    return [[k for k,y in zip(data['schema'][r['obs']['service']], flags) if y]
                       for r,flags in zip(rows, active, strict=True)]

@torch.inference_mode()
def predict():
    stats = json.loads((OUT/'fit.json').read_text())
    assert stats['plan'] == PROTOCOL
    previous = json.loads((ROOT/'repeats.json').read_text())
    hashes = dict(plan=PROTOCOL, fits=sha((OUT/'fit.json').read_bytes()))
    for split in SPLITS:
        batch, _, data, hints = prepare(split, vocabulary())
        raw = (PAIRED/(split+'.json')).read_bytes()
        assert sha(raw) == previous['hashes'][split]
        old = json.loads(raw)
        rows = data['rows']
        assert old['keys'] == [list(key(r)) for r in rows]
        runs = {}
        for seed in SEEDS:
            base = old['decisions'][str(seed)]
            runs[seed] = dict(boolean=base['boolean'], cue=[
                sorted(set(g).union(h)) if g else [] for g,h in zip(base['combined'], hints, strict=True)])
            for arm in VARIANTS:
                runs[seed][arm] = infer(arm, batch, data, seed, OUT, stats['fits'][str(seed)][arm])
        raw = json.dumps(dict(keys=old['keys'], decisions=runs, hints=hints), separators=(',', ':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        hashes[split] = sha(raw)
        print(split, hashes[split], flush=True)
    (OUT/'frozen.json').write_text(json.dumps(hashes, indent=2)+'\n')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:] == ['train']:
        train()
    elif not sys.argv[1:]:
        predict()
    else:
        raise ValueError('expected train or no arguments')
