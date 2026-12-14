"""Assistant-only training on wire points. A causal Transformer predicts the factors of the next point."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import random
import sys
import time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from . import archive, corpus, reading
from .fields import Fields
from .model import Encoder
from .sop import REF, ATOM, STR, parse
from .vss import DEVICE
from .wirelm import Block

DIM = 2048
ATOM_DIM = 384
MAX_COPY = 8
CONTEXT = 160
START, END, SENT, TURN, UNKNOWN = ('start',), ('close',), ('sentence',), ('turn',), ('unknown',)


def codes(schema, words):
    symbols = [START, END, SENT, TURN, UNKNOWN]
    for t, spec in sorted(schema['types'].items()):
        symbols.append(('type', t))
        for k, slot in sorted(spec['slots'].items()):
            symbols.append(('key', t, k))
            symbols.extend((ATOM, v) for v in slot['options'])
    symbols.extend((REF, i) for i in range(-48, 49) if i)
    symbols.extend(('copy', i) for i in range(MAX_COPY))
    symbols.extend((STR, w) for w in words)
    return list(dict.fromkeys(symbols))


class Codec:
    def __init__(self, schema, vocab, semantic, weights=None, meaning=None, copy_values=None, build_book=True):
        self.copy_values = set(copy_values) if copy_values is not None else None
        self.meaning = meaning
        self.weights = weights
        self.enc = Fields('wireVSS', DIM, schema)
        self.vocab = vocab
        self.symbols = codes(schema, vocab)
        self.ids = {symbol: i for i, symbol in enumerate(self.symbols)}
        self.small = Encoder(ATOM_DIM)
        self.known = {}
        self.semantic = None
        if semantic is not None:
            with np.load(semantic, allow_pickle=False) as src:
                self.semantic = dict(zip(src['words'].tolist(), src['vectors'].astype('f') / 384))
        elif weights or meaning:
            raise ValueError('VSA-only mode excludes pretrained features')
        if build_book:
            self.book = torch.tensor(np.stack([self.small.atom(json.dumps(k)) for k in self.symbols]), device=DEVICE)

    def point(self, v, texts=()):
        sem = np.zeros(300, dtype='f')
        lexical = np.zeros(ATOM_DIM, dtype='f')
        for text in texts:
            for word in text.lower().split():
                if self.semantic is not None:
                    sem += self.semantic.get(word, 0.)
                lexical += self.small.atom('input:' + word)
        if self.semantic is None:
            return np.concatenate((v, lexical / max(1., np.linalg.norm(lexical) / math.sqrt(ATOM_DIM)))).astype('f')
        return np.concatenate((v, sem * (math.sqrt(300) / max(1., np.linalg.norm(sem))),
                               lexical / max(1., np.linalg.norm(lexical) / math.sqrt(ATOM_DIM)))).astype('f')

    def control(self, atom):
        if atom not in self.known:
            self.known[atom] = self.point(self.enc.atom(atom))
        return self.known[atom]

    def end_user(self, texts):
        if not self.weights:
            return self.control('end:turn')
        v = self.control('end:turn').copy()
        sem = v[DIM:DIM+300]
        lex = v[DIM+300:]
        for text in texts:
            for w in text.lower().split():
                weight = self.weights.get(w, 3.)
                sem += weight * self.semantic.get(w, 0.)
                lex += weight * self.small.atom('input:' + w)
        sem *= 3 * math.sqrt(300) / max(np.linalg.norm(sem), .01)
        lex *= math.sqrt(ATOM_DIM) / max(np.linalg.norm(lex), .01)
        if self.meaning:
            # A separate bipolar role prevents collision with the unbound lower-case channel.
            lex[:] = 7 * math.sqrt(ATOM_DIM) * self.small.atom('meaning') * self.meaning(' '.join(texts))
        return v

    def rows(self, turns):
        """A single position per wire. Include all user points and label only assistant successors."""
        for t in turns:
            user = t['role'] == 'user'
            yield self.control('role:' + t['role']), (), None
            user_texts = []
            for sop in t['circuits']:
                ws = parse(sop)
                positions = {w.id: i for i,w in enumerate(ws)}
                for i, (w, p) in enumerate(zip(ws, self.enc.sentence(sop), strict=True)):
                    texts = tuple(v for k, v in w.strings())
                    if user:
                        user_texts.extend(texts)
                    symbols = [('type', w.type)]
                    for key, kind, value in w.slots:
                        symbols.extend([('key', w.type, key), (kind, positions[value]-i if kind == REF else value)])
                    symbols.append(END)
                    yield self.point(p, texts), texts[:MAX_COPY] if user else (), None if user else symbols
                yield self.control('end:sentence'), (), None if user else [SENT]
            yield (self.end_user(user_texts) if user else self.control('end:turn')), (), None if user else [TURN]

    def prefer_copy(self, text):
        if self.copy_values is not None:
            return text not in self.vocab or text in self.copy_values
        return self.vocab.get(text, 0) < (350 if self.weights else 75)

    def chunks(self, turns, score_from=0):
        rows = list(self.rows(turns))
        start = 0
        while start < len(rows)-1:
            end = min(start+(CONTEXT if not start else CONTEXT//2), len(rows)-1)
            base = max(0, end-CONTEXT)
            available = {}
            labels = []
            for i in range(base, end):
                for k, text in enumerate(rows[i][1]):
                    available[text] = (i-base, k)
                actions = rows[i+1][2]
                if not actions or i < start or i+1 < score_from:
                    continue
                ids, sources = [], []
                for a in actions:
                    src = -1
                    if a[0] == STR and a[1] in available and self.prefer_copy(a[1]):
                        src, k = available[a[1]]
                        a = ('copy', k)
                    ids.append(self.ids.get(a, self.ids[UNKNOWN]))
                    sources.append(src)
                labels.append((i-base, ids, sources))
            if labels:
                yield np.asarray([p for p,_,_ in rows[base:end]], dtype=np.float16), labels
            if end == len(rows)-1:
                break
            start = end


class Assistant(nn.Module):
    def __init__(self, width=384, layers=6, dropout=0., pure=False):
        super().__init__()
        self.drop = nn.Dropout(dropout)
        self.proj = nn.Linear(DIM+(0 if pure else 300)+ATOM_DIM, width)
        self.pos = nn.Embedding(CONTEXT, width)
        nn.init.normal_(self.pos.weight, std=.03)
        self.blocks = nn.Sequential(*(Block(width, width//64) for _ in range(layers)), nn.LayerNorm(width))
        self.state = nn.Linear(width, width)
        self.fields = nn.GRU(ATOM_DIM, width, batch_first=True)
        self.query = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, ATOM_DIM))
        self.source = nn.Linear(width, 96)
        self.copy = nn.Linear(width, 96)

    def encode(self, points):
        return self.blocks(self.proj(self.drop(points)) + self.pos(torch.arange(points.shape[1], device=points.device)))

    def scores(self, states, book):
        return self.query(states) @ book.T / math.sqrt(ATOM_DIM)

    def objective(self, batch, book):
        x, rows, columns, actions, sources = batch
        h = self.encode(x.float())
        initial = self.state(h[rows, columns]).unsqueeze(0)
        inputs = F.pad(actions[:, :-1].clamp(min=0), (1, 0))
        outputs, _ = self.fields(book[inputs], initial)
        valid = actions >= 0
        targets = actions[valid]
        scores = self.scores(outputs[valid], book)
        loss = F.cross_entropy(scores, targets)
        which, field = (sources >= 0).nonzero(as_tuple=True)
        if len(which):
            keys = self.source(h)[rows[which]]
            query = self.copy(outputs[which, field])
            scores = (keys * query[:,None]).sum(-1) / math.sqrt(96)
            future = torch.arange(h.shape[1], device=h.device)[None] > columns[which,None]
            loss = loss + .15 * F.cross_entropy(scores.masked_fill(future, -1.e4), sources[which,field])
        return loss


def pack_batch(group, device=DEVICE):
    shape = (len(group), max(len(x) for x,_ in group), group[0][0].shape[-1])
    x = np.zeros(shape, dtype=np.float16)
    labelled = []
    for b, (points, targets) in enumerate(group):
        x[b, :len(points)] = points
        labelled.extend((b, i, ids, src) for i, ids, src in targets)
    acts = np.full((len(labelled), max(len(a) for _,_,a,_ in labelled)), -1, dtype=np.int64)
    srcs = np.full_like(acts, -1)
    for i, (_, _, a, src) in enumerate(labelled):
        acts[i, :len(a)] = a
        srcs[i, :len(src)] = src
    rows, columns = zip(*[(r, c) for r,c,_,_ in labelled])
    return tuple(torch.as_tensor(a, device=device) for a in (x, rows, columns, acts, srcs))


def copy_candidates(turns, vocab, ratio):
    """Learn which literal values usually come from the user. Never inspect future user turns."""
    seen = Counter()
    for ts in turns:
        available = set()
        for t in ts:
            for circuit in t['circuits']:
                for w in parse(circuit):
                    values = [v for _,v in w.strings()]
                    if t['role']=='user':
                        available.update(values[:MAX_COPY])
                    else:
                        seen.update(v for v in values if v in available)
    return sorted(k for k,n in vocab.items() if seen[k] >= ratio*n)


def train(args):
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    turns = [seq for name in args.data.split(',') for _, split, seq in corpus.load(name)
             if split == 'train' and all(all(t['circuits']) for t in seq)]
    counts = Counter(v for ts in turns for t in ts if t['role']=='assistant' for c in t['circuits']
                     for w in parse(c) for _, v in w.strings())
    vocab = {k:v for k,v in sorted(counts.items()) if v >= args.min_freq}
    copy_values = copy_candidates(turns, vocab, args.copy_ratio) if args.copy_ratio is not None else None
    schema = reading.declared_schema()
    weights = {}
    if args.summary:
        counts=Counter()
        n=0
        for seq in turns:
            for t in seq:
                if t['role']=='user':
                    counts.update({w.lower() for sop in t['circuits'] for row in parse(sop)
                                   for _,text in row.strings() for w in text.split()})
                    n+=1
        weights={w: min(6., math.log((n+1)/(freq+1))) for w,freq in counts.items()}
    meaning = None
    if args.meaning:
        from .utterance import Meaning
        meaning = Meaning(args.models)
        meaning.prepare(' '.join(v for s in t['circuits'] for w in parse(s) for _,v in w.strings())
                        for ts in turns for t in ts if t['role']=='user')
    if args.mix:
        extra = []
        for _ in range(round(len(turns)*args.mix)):
            a,b = rng.sample(turns, 2)
            extra.append(a[:2]+b[:2])
        turns.extend(extra)
    codec = Codec(schema, vocab, args.models/'semantics.npz', weights, meaning, copy_values)
    examples = [s for ts in turns for s in codec.chunks(ts)]
    examples.sort(key=lambda s:len(s[0]))
    net = Assistant(args.width, args.layers, args.dropout).to(DEVICE)
    if args.init:
        cfg, state = archive.unpack(args.init)
        if cfg['schema'] != schema or cfg['architecture'] != 'assistant-v1':
            raise ValueError('incompatible predictor')
        net.load_state_dict(state)
    opt = torch.optim.AdamW(net.parameters(), fused=DEVICE=='cuda', betas=(.9,.98), weight_decay=.04)
    batches = [pack_batch(examples[i:i+args.batch]) for i in range(0,len(examples),args.batch)]
    path = args.models/'assistant.zip'
    report = dict(init=args.init.parent.name if args.init else None, min_freq=args.min_freq,
                  batch=args.batch, lr=args.lr, meaning=args.meaning, mix=args.mix, summary=args.summary, dropout=args.dropout, data=args.data, seed=args.seed, layers=args.layers, width=args.width, train_items=len(turns),
                  symbols=len(codec.symbols), literals=len(vocab), parameters=sum(p.numel() for p in net.parameters()),
                  positions=sum(len(b[1]) for b in batches), losses=[])
    if copy_values is not None:
        report.update(copy_ratio=args.copy_ratio, copy_candidates=len(copy_values))
    print(report,file=sys.stderr,flush=True)
    del examples
    step = 0
    for epoch in range(args.epochs):
        rng.shuffle(batches)
        total = 0
        start = time.monotonic()
        for batch in batches:
            step += 1
            lr = args.lr * min(1.,step/150) * (.6+.4*math.cos(math.pi*step/(len(batches)*args.epochs)))
            opt.param_groups[0]['lr'] = lr
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda', dtype=torch.bfloat16, enabled=DEVICE=='cuda'):
                loss = net.objective(batch, codec.book)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.)
            opt.step()
            total += loss.item()
        report['losses'].append(round(total/len(batches),5))
        print(epoch+1, report['losses'][-1], round(time.monotonic()-start,2), file=sys.stderr, flush=True)
        if (epoch+1)%args.save_every==0 or epoch+1==args.epochs:
            tmp = path.with_suffix('.tmp')
            archive.pack(tmp, net, int8=True, width=args.width, layers=args.layers, schema=schema, vocab=vocab,
                         epoch=epoch+1, weights=weights, meaning=args.meaning, copy_values=copy_values, architecture='assistant-v1')
            tmp.replace(path)
            report['bytes'] = path.stat().st_size
            args.report.write_text(json.dumps(report, indent=2)+'\n')


def load(folder):
    cfg, weights = archive.unpack(folder/'assistant.zip')
    pure = cfg.get('pure', False)
    net = Assistant(cfg['width'], cfg['layers'], pure=pure)
    net.load_state_dict(weights)
    from .utterance import Meaning
    meaning = Meaning(folder) if cfg.get('meaning') else None
    return Codec(cfg['schema'], cfg['vocab'], None if pure else folder/'semantics.npz', cfg.get('weights'), meaning, cfg.get('copy_values')), net.to(DEVICE).eval(), cfg['epoch']


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--init', type=Path)
    ap.add_argument('--models', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    ap.add_argument('--epochs', type=int, default=15)
    ap.add_argument('--layers', type=int, default=6)
    ap.add_argument('--width', type=int, default=384)
    ap.add_argument('--min-freq', type=int, default=3)
    ap.add_argument('--batch', type=int, default=24)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--save-every', type=int, default=3)
    ap.add_argument('--meaning', action='store_true')
    ap.add_argument('--copy-ratio', type=float)
    ap.add_argument('--mix', type=float, default=0.)
    ap.add_argument('--summary', action='store_true')
    ap.add_argument('--dropout', type=float, default=0.)
    ap.add_argument('--lr', type=float, default=.00055)
    args = ap.parse_args()
    if args.meaning and not args.summary:
        ap.error('--meaning requires --summary')
    train(args)
