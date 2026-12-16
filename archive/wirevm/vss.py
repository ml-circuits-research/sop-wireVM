"""Self-supervised prediction over reader outputs. Alternatives are scored without training on test turns."""
import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from . import archive, corpus, reading, wireseq
from .contracts import Contract
from .model import Encoder
from .sop import REF, STR, parse
from .wirelm import Block

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
LIMIT = 256


class Positions(Encoder):
    """One position per wire or per circuit. Relative references never expose a future wire's contents."""
    def __init__(self, mode, dim, schema=None, ordered=False, position_only=False):
        super().__init__(dim)
        self.mode = mode
        self.ordered = ordered
        self.position_only = position_only
        self.contract = Contract(schema) if schema and mode != 'text' else None
        self.keys = {}
        if self.contract:
            for name, slots in self.contract.slots.items():
                for key, spec in slots.items():
                    # A slot has an owner, a key and a declared value domain.
                    domain = spec['kinds'] + spec['options'] + spec['targets']
                    domain_vector = self.unit(sum(self.atom('domain:' + t) for t in domain))
                    self.keys[name, key] = self.unit(self.atom('type:' + name)*self.atom('key:' + key)
                                                    + self.atom('slot-domain')*domain_vector)

    def role(self, name, key):
        return self.keys[name, key] if self.contract else self.atom('key:' + key)

    def local(self, name, slots):
        if self.contract:
            self.contract.check_slots(name, slots)
        v = self.atom('type:' + name).copy()
        for i, (key, kind, val) in enumerate(slots):
            if kind == REF:
                value = self.atom('offset:' + str(val))
            elif kind == STR:
                value = self.unit(sum(self.atom('word:' + t.lower()) for t in val.split()))
                v += value
            else:
                value = self.atom('atom:' + val)
            role = self.role(name, key)
            v += role * value
            if self.ordered:
                # Preserve exact case, multiword literals and order, including repeated keys.
                exact = self.atom('literal:' + val) if kind == STR else value
                v += .35 * self.atom('slot-index:' + str(i)) * role * exact
        return self.unit(v)

    def linked(self, name, slots, base, pos, vectors, incoming):
        """One-hop links to known targets and incoming edges. Always retain the offset in base."""
        edges = list(incoming)
        for key, kind, delta in slots:
            if kind == REF and pos + delta < len(vectors):
                edges.append(self.role(name, key) * vectors[pos + delta])
        return self.unit(base + self.unit(sum(edges))) if edges else base

    def wire_points(self, sop, local_only=False):
        wires = parse(sop)
        index = {w.id: i for i, w in enumerate(wires)}
        if len(index) != len(wires):
            raise ValueError('duplicate wire id')
        slots = [[(k, kind, index[v]-i if kind == REF else v) for k, kind, v in w.slots]
                 for i, w in enumerate(wires)]
        vectors = [self.local(w.type, row) for w, row in zip(wires, slots)]
        if self.contract and not local_only:
            incoming = [[] for _ in wires]
            whole = self.mode == 'circuitVSS'
            for i, (w, row) in enumerate(zip(wires, slots)):
                for key, kind, delta in row:
                    if kind != REF:
                        continue
                    if not delta or wires[i+delta].type not in self.contract.slots[w.type][key]['targets']:
                        raise ValueError(f'invalid reference from {w.id}.{key}')
                    if delta > 0 or whole:
                        incoming[i+delta].append(self.atom('inverse')*self.role(w.type, key)*vectors[i])
            vectors = [self.linked(w.type, row, vectors[i], i, vectors if whole else vectors[:i], incoming[i])
                       for i, (w, row) in enumerate(zip(wires, slots))]
        return vectors

    def sentence(self, sop, local_only=False):
        vectors = self.wire_points(sop, local_only)
        if self.mode == 'circuitVSS':
            return [self.bundle_circuit(vectors)]
        return vectors

    def bundle_circuit(self, vectors):
        if self.position_only:
            return self.unit(sum(self.atom('pos:' + str(i))*v for i, v in enumerate(vectors)))
        return self.unit(sum(v + self.atom('pos:' + str(i))*v for i, v in enumerate(vectors)))

    def turn(self, t):
        result = [self.atom('role:' + t['role'])]
        for text, sop in zip(t['texts'], t['circuits']):
            if self.mode == 'text':
                result.extend(self.atom('token:' + tok) for tok in wireseq.words(text))
            else:
                result.extend(self.sentence(sop))
            result.append(self.atom('end:sentence'))
        result.append(self.atom('end:turn'))
        return result


class Predictor(nn.Module):
    def __init__(self, width=512, layers=8, dim=None):
        super().__init__()
        dim = width if dim is None else dim
        if width <= 0 or width % 64 or dim <= 0:
            raise ValueError('width must be a positive multiple of 64 and point dimension must be positive')
        self.pos = nn.Embedding(LIMIT, width)
        nn.init.normal_(self.pos.weight, std=.02)
        self.project = nn.Linear(dim, width)
        self.blocks = nn.Sequential(*(Block(width, width//64) for _ in range(layers)))
        self.output = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, dim))

    def forward(self, seq):
        x = self.project(seq) + self.pos(torch.arange(seq.shape[1], device=seq.device))
        return F.normalize(self.output(self.blocks(x)).float(), dim=-1)


def train(enc, data, epochs, path, seed, layers, int8=False, width=512):
    """Sample negatives from the same training batch. The only target is the observed next position."""
    torch.manual_seed(seed)
    rng = random.Random(seed)
    net = Predictor(width, layers, enc.dim).to(DEVICE)
    opt = torch.optim.AdamW(net.parameters(), lr=.00025, fused=DEVICE == 'cuda')
    parts = []
    for _, split, turns in data:
        if split != 'train':
            continue
        seq = [x for t in turns for x in enc.turn(t)]
        for i in range(0, len(seq)-1, LIMIT):
            parts.append(torch.tensor(np.asarray(seq[i:i+LIMIT+1]), dtype=torch.float32))
    parts.sort(key=len)
    batches = [parts[i:i+32] for i in range(0, len(parts), 32)]
    losses = []
    for _ in range(epochs):
        rng.shuffle(batches)
        total = count = 0
        for batch in batches:
            seq = nn.utils.rnn.pad_sequence(batch, batch_first=True).to(DEVICE)
            valid = seq[:, 1:].abs().sum(-1) > 0
            target = F.normalize(seq[:, 1:][valid], dim=-1)
            with torch.autocast('cuda', dtype=torch.bfloat16, enabled=DEVICE == 'cuda'):
                pred = net(seq[:, :-1])[valid]
                negatives = target[torch.randint(len(target), (256,), device=DEVICE)]
                scores = torch.cat([(pred*target).sum(-1, keepdim=True), pred @ negatives.T], dim=1)
                loss = F.cross_entropy(scores.float()*16, torch.zeros(len(pred), dtype=torch.long, device=DEVICE))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.)
            opt.step()
            total += loss.item() * len(pred)
            count += len(pred)
        losses.append(round(total/count, 4))
        print(enc.mode, len(losses), losses[-1], file=sys.stderr, flush=True)
    from .fields import Fields
    architecture = 'vss-fields-v1' if isinstance(enc, Fields) else 'vss-v1'
    archive.pack(path, net, int8=int8, architecture=architecture, schema=enc.contract.schema if enc.contract else None,
                 mode=enc.mode, width=width, dim=enc.dim, layers=layers,
                 ordered=enc.ordered, position_only=enc.position_only)
    return dict(loss=losses, positions=count, parameters=sum(p.numel() for p in net.parameters()))


def load(path):
    config, weights = archive.unpack(path)
    dim = config.get('dim', config['width'])
    net = Predictor(config['width'], config['layers'], dim)
    net.load_state_dict(weights)
    if config.get('architecture') == 'vss-fields-v1':
        from .fields import Fields
        return Fields(config['mode'], dim, config['schema']), net.to(DEVICE).eval()
    return Positions(config['mode'], dim, config.get('schema'), config.get('ordered', False),
                     config.get('position_only', False)), net.to(DEVICE).eval()


@torch.no_grad()
def rank(enc, net, context, choices):
    """Mean cosine of predicted vs observed positions. Subtract the same reply scored without context."""
    prefix = [x for t in context for x in enc.turn(t)]
    seqs, lengths = [], []
    for choice in choices:
        reply = enc.turn(choice)
        if len(reply) > LIMIT:
            raise ValueError('candidate exceeds context window')
        for prior in (prefix, []):
            seqs.append(torch.tensor(np.asarray(prior[-(LIMIT-len(reply)+1):] + reply), dtype=torch.float32))
            lengths.append(len(reply)-1)
    batch = nn.utils.rnn.pad_sequence(seqs, batch_first=True).to(DEVICE)
    cos = (net(batch[:, :-1]) * F.normalize(batch[:, 1:], dim=-1)).sum(-1)
    scores = torch.stack([cos[i, len(s)-n-1:len(s)-1].mean() for i, (s, n) in enumerate(zip(seqs, lengths))])
    return (scores[::2] - scores[1::2]).tolist()


def groups(data, seed):
    """Balanced blocks. Every held-out first reply is the correct answer once and a distractor three times."""
    train = {t['text'] for _, split, turns in data if split == 'train' for t in turns}
    pool = {}
    for _, split, turns in data:
        if split == 'test' and len(turns) >= 2 and turns[1]['text'] not in train:
            pool.setdefault(turns[1]['text'], turns[:2])
    pairs = list(pool.values())
    random.Random(seed).shuffle(pairs)
    for i in range(0, len(pairs)-3, 4):
        block = pairs[i:i+4]
        if len({t['role'] for _, t in block}) != 1:
            continue
        yield block


def evaluate(enc, net, blocks, checks=None):
    correct = accepted = total = 0
    for block in blocks:
        choices = [reply for _, reply in block]
        for gold, (prompt, _) in enumerate(block):
            scores = rank(enc, net, [prompt], choices)
            total += 1
            for i in sorted(range(len(scores)), key=scores.__getitem__, reverse=True):
                if checks is None or all(checks[c] for c in choices[i]['circuits']):
                    correct += i == gold
                    accepted += 1
                    break
    return dict(correct=correct, accepted=accepted, total=total)


def complete(name):
    return [row for row in corpus.load(name)
            if all(all(t['circuits']) for t in row[2]) and (len(row[2]) > 1 or not row[2][0]['role'])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True, help='comma-separated domains, SODA first for evaluation')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--modes', default='wireVSS,circuitVSS,text')
    ap.add_argument('--fields', action='store_true', help='compose wires from schema roles and atomic values')
    ap.add_argument('--ordered', action='store_true', help='bind exact slot values to their positions')
    ap.add_argument('--position-only', action='store_true', help='omit the unbound sum in circuit points')
    ap.add_argument('--offset-only', action='store_true', help='reproduce the initial representation')
    ap.add_argument('--int8', action='store_true')
    ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--width', type=int, default=512)
    ap.add_argument('--dim', type=int, help='VSA components, defaults to network width')
    ap.add_argument('--layers', type=int, default=8)
    args = ap.parse_args()
    if args.fields and (args.ordered or args.offset_only or args.position_only):
        ap.error('--fields defines its own bindings')
    dim = args.width if args.dim is None else args.dim
    names = args.data.split(',')
    first = complete(names[0])
    data = first + [row for name in names[1:] for row in complete(name) if row[1] == 'train']
    blocks = list(groups(data, args.seed))
    report = dict(dim=dim, width=args.width, layers=args.layers, seed=args.seed, epochs=args.epochs, data=names, device=DEVICE, int8=args.int8,
                  training_items=sum(s == 'train' for _, s, _ in data))
    schema = None if args.offset_only else reading.declared_schema()
    report.update(fields=args.fields, ordered=args.ordered, position_only=args.position_only)
    report['schema'] = schema['header'] if schema else None
    for mode in args.modes.split(','):
        started = time.monotonic()
        path = args.out / (mode + '.zip')
        if args.fields and mode != 'text':
            from .fields import Fields
            encoder = Fields(mode, dim, schema)
        else:
            encoder = Positions(mode, dim, schema, args.ordered, args.position_only)
        fit = train(encoder, data, args.epochs, path, args.seed, args.layers, args.int8, args.width)
        fit['train_and_pack_seconds'] = round(time.monotonic()-started, 2)
        enc, net = load(path)
        report[mode] = dict(fit, **evaluate(enc, net, blocks), bytes=path.stat().st_size)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
