"""decodeNL. Learn a permutation and the gap after each literal from reader pairs. Copy every occurrence once."""
import argparse
import json
import itertools
import random
from collections import Counter, defaultdict

import torch
from torch import nn
from torch.nn import functional as F

from . import archive, textdata
from .sop import parse

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'


def features(sop):
    wires = parse(sop)
    incoming = defaultdict(list)
    for i, w in enumerate(wires):
        for k, ref in w.refs():
            incoming[ref].append((k, i))
    out = []
    positions = {w.id: i for i, w in enumerate(wires)}
    for i, w in enumerate(wires):
        for k, v in w.strings():
            for token in v.split():
                attrs = [w.type, 'key:' + k, 'word:' + token.lower(), 'cap:' + str(token[0].isupper())]
                attrs += ['in:' + key + str(j-i) for key, j in incoming[w.id]]
                attrs += ['out:' + key + str(positions[ref]-i) for key, ref in w.refs()]
                attrs += [key + '=' + val for key, kind, val in w.slots if kind == 'atom']
                out.append((token, attrs))
    return out


def align(words, text):
    """Match the longest unused literal at each position. Resolve repeated strings stably."""
    order, gaps = [], []
    unused = sorted(range(len(words)), key=lambda i: -len(words[i]))
    pos = 0
    while pos < len(text):
        i = next((j for j in unused if text.startswith(words[j], pos)), None)
        if i is None:
            if text[pos].isalnum() or not gaps:
                return None
            gaps[-1] += text[pos]
            pos += 1
        else:
            unused.remove(i)
            order.append(i)
            gaps.append('')
            pos += len(words[i])
    if unused or not order:
        return None
    return order, gaps


class DecodeNL(nn.Module):
    def __init__(self, vocab, gaps):
        super().__init__()
        self.vocab, self.gaps = vocab, gaps
        self.embedding = nn.Embedding(len(vocab)+1, 96, padding_idx=0)
        self.encoder = nn.GRU(96, 64, batch_first=True, bidirectional=True, num_layers=2)
        self.out = nn.Linear(128, 1 + len(gaps))

    def forward(self, ids):
        y, _ = self.encoder(self.embedding(ids).sum(2))
        return self.out(y)

    def inputs(self, feats):
        return [[self.vocab.get(a, 0) for a in attrs] for _, attrs in feats]

    @torch.no_grad()
    def decode(self, sop):
        feats = features(sop)
        if not feats:
            return '', []
        ids = self.inputs(feats)
        pred = self(tensor([ids]))[0]
        order = (torch.arange(len(ids), device=DEVICE) + pred[:, 0]).argsort(stable=True).tolist()
        gaps = pred[:, 1:].argmax(-1).tolist()
        return ''.join(feats[i][0] + self.gaps[gaps[i]] for i in order).strip(), [feats[i][0] for i in order]


def tensor(batch):
    n = max(map(len, batch))
    m = max(len(x) for row in batch for x in row)
    return torch.tensor([[list(x) + [0]*(m-len(x)) for x in row] + [[0]*m]*(n-len(row))
                         for row in batch], device=DEVICE)


def load(path):
    cfg, state = archive.unpack(path)
    net = DecodeNL(cfg['vocab'], cfg['gaps'])
    net.load_state_dict(state)
    return net.to(DEVICE).eval()


def train(data, epochs, path, seed):
    torch.manual_seed(seed)
    rng = random.Random(seed)
    vocab, gaps, seen, rows = Counter(), Counter(), set(), []
    for name in data:
        for row in textdata.load(name, 'realize', 'train'):
            text = row['text']
            if text in seen:
                continue
            seen.add(text)
            feats = features(row['input'])
            aligned = align([word for word, _ in feats], text)
            if not aligned:
                continue
            order, spaces = aligned
            gaps.update(spaces)
            vocab.update(a for _, attrs in feats for a in attrs)
            rows.append((feats, order, spaces))
    vocab = {a: i+1 for i, a in enumerate(a for a in vocab if vocab[a] >= 3)}
    gaps = [s for s, _ in gaps.most_common(32)]
    net = DecodeNL(vocab, gaps).to(DEVICE)
    opt = torch.optim.AdamW(net.parameters(), lr=.003)
    examples = []
    for feats, order, spaces in rows:
        labels = [(order.index(i)-i, gaps.index(spaces[order.index(i)]) if spaces[order.index(i)] in gaps else -100)
                  for i in range(len(order))]
        examples.append((net.inputs(feats), labels))
    examples.sort(key=lambda x: len(x[0]))
    batches = []
    for _, group in itertools.groupby(examples, key=lambda x: len(x[0])):
        group = list(group)
        batches.extend(group[i:i+128] for i in range(0, len(group), 128))
    for _ in range(epochs):
        rng.shuffle(batches)
        for batch in batches:
            ids, labels = zip(*batch)
            x = tensor(ids)
            target = tensor(labels)
            valid = torch.arange(x.shape[1], device=DEVICE)[None, :] < torch.tensor(list(map(len, ids)), device=DEVICE)[:, None]
            y, t = net(x)[valid], target[valid]
            loss = F.smooth_l1_loss(y[:, 0], t[:, 0].float()) + F.cross_entropy(y[:, 1:], t[:, 1])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.)
            opt.step()
    archive.pack(path, net, vocab=vocab, gaps=gaps, architecture='pointer-v1')
    net = load(path)
    report = Counter(train=len(rows), unaligned=len(seen)-len(rows))
    for name in data:
        for row in textdata.load(name, 'realize', 'test'):
            text, sop = row['text'], row['input']
            if text in seen:
                continue
            seen.add(text)
            result, tokens = net.decode(sop)
            words = [word for word, _ in features(sop)]
            target = align(words, text)
            report['test'] += 1
            report['exact'] += result == text
            report['copied'] += Counter(words) == Counter(tokens)
            if target:
                correct = [words[i] for i in target[0]]
                report['aligned'] += 1
                report['wire_order'] += words == correct
                report['pointer_order'] += tokens == correct
    print(json.dumps(dict(report, data=data, epochs=epochs, seed=seed, device=DEVICE), indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--epochs', type=int, default=8)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    train(a.data.split(','), a.epochs, a.out, a.seed)
