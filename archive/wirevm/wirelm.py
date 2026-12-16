"""A sequence model over wires: it reads the input wires and writes output wires (syntax wires and tool calls)
or text, one token at a time, the way a language model writes words (DS33).

It is a plain decoder-only transformer over the tokens of wirevm/wireseq.py: the input, <sep>, then the output;
the loss is on the output only. It names no wire type and no key: everything it writes is a token learned from
the data, and what it writes is turned back into wires by wireseq.tokens_to_wires, which names every malformed
piece instead of repairing it.

Needs PyTorch. On the DGX Spark it runs on the GPU in bfloat16; here it runs on the CPU, small, as a smoke test.

  python3 -m wirevm.wirelm train --data text-v1 --tasks realize,document,explain --size small --out runs/wirelm/small
  python3 -m wirevm.wirelm eval  --data text-v1 --model runs/wirelm/small --limit 500
"""
import argparse
import json
import math
import os
import random
import re
import time
from collections import Counter

from . import wireseq
from .sop import ATOM, REF, STR, Wire, parse

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
except ImportError:                                  # the rest of the repository does not need PyTorch
    torch = None
    nn = None

SIZES = {                                            # layers, width, heads, longest sequence
    'tiny': (2, 128, 4, 1024),
    'small': (6, 384, 6, 2048),
    'base': (12, 768, 12, 2048),
    'large': (24, 1024, 16, 4096),
}


# ---- rows to token sequences ------------------------------------------------------------------------------------

def _wires(sop, prefix):
    """The wires of a circuit with ids unique inside one example."""
    wires = parse(sop)
    names = {w.id: f'{prefix}{w.id}' for w in wires}
    return [Wire(names[w.id], w.type, [(k, kind, names.get(v, v) if kind == REF else v) for k, kind, v in w.slots])
            for w in wires]


def pair(row):
    """(input tokens, output tokens, number of input wires) of one row of wirevm/textdata.py."""
    index = {}
    if row['task'] == 'realize':
        return ['<wires>'] + wireseq.wires_to_tokens(_wires(row['input'], 'i'), 0, index), ['<text>'] + wireseq.text_to_tokens(row['text']), None
    if row['task'] == 'document':
        out, n = [], 0
        for k, sop in enumerate(row['circuits']):
            ws = _wires(sop, f's{k}.')
            out += wireseq.wires_to_tokens(ws, n, index)
            n += len(ws)
        return ['<doc>'], out, 0
    if row['task'] in ('dialogue', 'reply'):
        turns = row['turns'] if row['task'] == 'dialogue' else row['context'] + [row['turn']]
        toks, n, cut = [], 0, 0
        for k, turn in enumerate(turns):
            if row['task'] == 'reply' and k == len(turns) - 1:
                cut = len(toks)
            ws = [Wire(f't{k}', 'doc.turn', [('role', ATOM, turn['role'])])]
            for j, sop in enumerate(turn['circuits']):
                ws += _wires(sop, f't{k}.{j}.')
            toks += wireseq.wires_to_tokens(ws, n, index)
            n += len(ws)
        if row['task'] == 'dialogue':
            return ['<doc>'], toks, 0
        offset = sum(1 + sum(len(parse(c)) for c in t['circuits']) for t in turns[:-1])
        return ['<doc>'] + toks[:cut], toks[cut:], offset
    if row['task'] == 'continue':
        src, n = [], 0
        for k, sop in enumerate(row['context']):
            ws = _wires(sop, f's{k}.')
            src += wireseq.wires_to_tokens(ws, n, index)
            n += len(ws)
        out = _wires(row['output'], 'o.')
        return ['<wires>'] + src, wireseq.wires_to_tokens(out, n, index), n
    if row['task'] == 'explain':
        inp = _wires(row['input'], 'q.')
        src = wireseq.wires_to_tokens(inp, 0, index)
        calls = {w.id: w for w in (_wires(c, 'c.')[0] for c in row['calls'])}
        n, out = len(inp), []
        for k, step in enumerate(row['steps']):
            ws = [calls['c.' + c] for c in step['calls']] + _wires(step['output'], f'a{k}.')
            out += wireseq.wires_to_tokens(ws, n, index)
            n += len(ws)
        out += wireseq.wires_to_tokens([Wire('h', 'tool.halt', [('answer', STR, row['answer'])])], n, index)
        return ['<wires>'] + src, out, len(inp)
    raise ValueError(row['task'])


# ---- the model --------------------------------------------------------------------------------------------------

if torch is not None:
    class Block(nn.Module):
        def __init__(self, width, heads):
            super().__init__()
            self.ln1, self.ln2 = nn.LayerNorm(width), nn.LayerNorm(width)
            self.attn = nn.Linear(width, 3 * width)
            self.proj = nn.Linear(width, width)
            self.mlp = nn.Sequential(nn.Linear(width, 4 * width), nn.GELU(), nn.Linear(4 * width, width))
            self.heads = heads

        def forward(self, x, cache=None):
            """cache: None in training; in generation a list that keeps this block's keys and values, so a new
            token attends to the earlier ones without computing them again."""
            b, t, c = x.shape
            q, k, v = self.attn(self.ln1(x)).split(c, dim=2)
            q, k, v = (z.view(b, t, self.heads, c // self.heads).transpose(1, 2) for z in (q, k, v))
            if cache is not None:
                if cache:
                    k, v = torch.cat([cache[0], k], dim=2), torch.cat([cache[1], v], dim=2)
                cache[:] = [k, v]
            y = F.scaled_dot_product_attention(q, k, v, is_causal=t > 1)
            x = x + self.proj(y.transpose(1, 2).reshape(b, t, c))
            return x + self.mlp(self.ln2(x))

    class WireLM(nn.Module):
        def __init__(self, vocab, layers, width, heads, longest):
            super().__init__()
            self.tok = nn.Embedding(vocab, width)
            self.pos = nn.Embedding(longest, width)
            self.blocks = nn.ModuleList(Block(width, heads) for _ in range(layers))
            self.ln = nn.LayerNorm(width)
            self.head = nn.Linear(width, vocab, bias=False)
            self.head.weight = self.tok.weight
            self.longest = longest
            for m in self.modules():
                if isinstance(m, (nn.Linear, nn.Embedding)):
                    nn.init.normal_(m.weight, std=0.02)
                    if getattr(m, 'bias', None) is not None:
                        nn.init.zeros_(m.bias)

        def forward(self, ids, caches=None, start=0):
            x = self.tok(ids) + self.pos(torch.arange(start, start + ids.shape[1], device=ids.device))
            for n, block in enumerate(self.blocks):
                x = block(x, None if caches is None else caches[n])
            return self.head(self.ln(x))


def _device():
    return 'cuda' if torch.cuda.is_available() else 'cpu'


def _examples(rows, vocab, longest):
    out, dropped = [], 0
    for row in rows:
        src, tgt, _ = pair(row)
        ids = vocab.encode(['<bos>'] + src + ['<sep>'] + tgt + ['<eos>'])
        if len(ids) > longest:
            dropped += 1
            continue
        out.append((ids, len(src) + 2))
    return out, dropped


def _batches(examples, tokens_per_batch, rng):
    examples = sorted(examples, key=lambda e: len(e[0]))
    batches, cur, longest = [], [], 0
    for ex in examples:
        longest = max(longest, len(ex[0]))
        if cur and longest * (len(cur) + 1) > tokens_per_batch:
            batches.append(cur)
            cur, longest = [], len(ex[0])
        cur.append(ex)
    if cur:
        batches.append(cur)
    rng.shuffle(batches)
    return batches


def _tensor(batch, device):
    t = max(len(ids) for ids, _ in batch)
    x = torch.zeros(len(batch), t, dtype=torch.long)
    mask = torch.zeros(len(batch), t, dtype=torch.bool)
    for n, (ids, start) in enumerate(batch):
        x[n, :len(ids)] = torch.tensor(ids)
        mask[n, start:len(ids)] = True                # predict the output tokens and <eos>
    return x.to(device), mask.to(device)


def train(data, tasks, size, out, epochs=10, rate=None, tokens_per_batch=None, seed=1, limit=None, init=None,
          replay=None, replay_tasks=None, replay_share=0.5, log=print):
    """Train a model on the training rows of these tasks. init: a trained model's folder to start from (fine-tuning,
    for example a general model taught the tool calls of one domain); its vocabulary is kept and extended, and the
    size is its size. data may name several datasets, joined by commas.

    replay: datasets the model learned before (joined by commas), of which rows of replay_tasks are mixed in so
    that they make replay_share of what it trains on. A fine-tuned model that sees only the new data forgets the
    old (measured for teaching a TWire: old families 99.5% with replay, down to 88.8% without, DS29)."""
    from . import textdata
    torch.manual_seed(seed)
    rng = random.Random(seed)
    rows = [r for name in data.split(',') for r in textdata.load(name, split='train') if r['task'] in tasks]
    rng.shuffle(rows)
    rows = rows[:limit] if limit else rows
    if replay:
        rtasks = set(replay_tasks or tasks)
        old = [r for name in replay.split(',') for r in textdata.load(name, split='train') if r['task'] in rtasks]
        rng.shuffle(old)
        want = int(len(rows) * replay_share / (1 - replay_share))
        rows = rows + old[:want]
        rng.shuffle(rows)
        tasks = set(tasks) | rtasks
        log(f'{min(want, len(old))} rows replayed from {replay} ({", ".join(sorted(rtasks))})')
    device = _device()
    if init:
        base, vocab, config = load(init)
        size = config['size']
        known = len(vocab)
        vocab = wireseq.Vocabulary(vocab.itos[len(wireseq.Vocabulary()):] + [t for r in rows for part in pair(r)[:2] for t in part])
        layers, width, heads, longest = SIZES[size]
        model = WireLM(len(vocab), layers, width, heads, longest).to(device)
        state = base.state_dict()
        with torch.no_grad():
            for key, value in model.state_dict().items():
                if key in ('tok.weight', 'head.weight'):
                    value[:known] = state[key][:known]
                else:
                    value.copy_(state[key])
        log(f'starting from {init} ({known} tokens; {len(vocab) - known} new)')
    else:
        layers, width, heads, longest = SIZES[size]
        vocab = wireseq.Vocabulary(tok for r in rows for part in pair(r)[:2] for tok in part)
        model = WireLM(len(vocab), layers, width, heads, longest).to(device)
    examples, dropped = _examples(rows, vocab, longest)
    params = sum(p.numel() for p in model.parameters())
    rate = rate or (3e-4 if width >= 768 else 1e-3)
    tokens_per_batch = tokens_per_batch or (65536 if device == 'cuda' else 8192)
    opt = torch.optim.AdamW(model.parameters(), lr=rate, weight_decay=0.1, betas=(0.9, 0.95))
    steps = epochs * len(_batches(examples, tokens_per_batch, random.Random(0)))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * min(s, steps) / steps)))
    log(f'{len(examples)} examples ({dropped} longer than {longest} tokens dropped), vocabulary {len(vocab)}, '
        f'{params / 1e6:.1f}M parameters, {steps} steps on {device}')
    started, step = time.time(), 0
    for epoch in range(epochs):
        total = count = 0
        for batch in _batches(examples, tokens_per_batch, rng):
            x, mask = _tensor(batch, device)
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=device == 'cuda'):
                logits = model(x[:, :-1])
            loss = F.cross_entropy(logits.float().reshape(-1, logits.shape[-1])[mask[:, 1:].reshape(-1)],
                                   x[:, 1:].reshape(-1)[mask[:, 1:].reshape(-1)])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            step += 1
            total, count = total + loss.item() * mask.sum().item(), count + mask.sum().item()
        log(f'epoch {epoch + 1}: loss {total / count:.3f}, {time.time() - started:.0f} s')
    from .archive import pack
    config = {'size': size, 'tasks': sorted(tasks), 'data': data, 'vocab': vocab.itos, 'seed': seed, 'epochs': epochs,
                   'examples': len(examples), 'parameters': params, 'seconds': round(time.time() - started),
                   'device': device}
    if str(out).endswith('.zip'):
        pack(out, model, **config)
    else:
        os.makedirs(out, exist_ok=True)
        torch.save(model.state_dict(), os.path.join(out, 'model.pt'))
        with open(os.path.join(out, 'config.json'), 'w') as fh:
            json.dump(config, fh)
    return model, vocab


def load(folder):
    if str(folder).endswith('.zip'):
        from .archive import unpack
        config, weights = unpack(folder)
    else:
        with open(os.path.join(folder, 'config.json')) as fh:
            config = json.load(fh)
        weights = torch.load(os.path.join(folder, 'model.pt'), map_location='cpu', weights_only=True)
    vocab = wireseq.Vocabulary()
    vocab.itos, vocab.stoi = config['vocab'], {t: n for n, t in enumerate(config['vocab'])}
    model = WireLM(len(vocab), *SIZES[config['size']])
    model.load_state_dict(weights)
    return model.to(_device()).eval(), vocab, config


@torch.no_grad() if torch is not None else (lambda f: f)
def generate(model, vocab, src, most=1024, words=None):
    """Greedy continuation of <bos> src <sep> until <eos>: the output tokens.

    words: for realisation, the tokens of the circuit's strings (a Counter). Each is written exactly once and no
    other word is, as soplang-nlu's own check demands of a reading (every word of the text in the circuit, once);
    punctuation that is not in the circuit is free but never twice in a row, and <eos> comes when every token of
    the circuit is used."""
    device = next(model.parameters()).device
    ids = vocab.encode(['<bos>'] + src + ['<sep>'])
    start = len(ids)
    caches = [[] for _ in model.blocks]
    logits = model(torch.tensor([ids], device=device), caches, 0)
    left = None
    if words is not None:
        left = {vocab.stoi[w]: n for w, n in words.items() if w in vocab.stoi}
        free = torch.tensor([bool(re.match(r'[^\w\s]', t)) or t in ('<sp>', '<g>', '<text>') for t in vocab.itos], device=device)
    while len(ids) < min(model.longest, start + most):
        row = logits[0, -1]
        if left is not None:
            allowed = free.clone() if not (ids[-1] < len(free) and free[ids[-1]] and len(ids) > start) else torch.zeros_like(free)
            for n, count in left.items():
                allowed[n] = count > 0
            allowed[vocab.stoi['<eos>']] = not any(left.values())
            row = row.masked_fill(~allowed, float('-inf'))
        nxt = int(row.argmax())
        if left is not None and nxt in left:
            left[nxt] -= 1
        if vocab.itos[nxt] == '<eos>':
            break
        ids.append(nxt)
        logits = model(torch.tensor([[nxt]], device=device), caches, len(ids) - 1)
    return vocab.decode(ids[start:])


# ---- evaluation -------------------------------------------------------------------------------------------------

def _literal_words(wires):
    return [tok for w in wires for k, kind, v in w.slots if kind == STR for tok in wireseq.words(v)]


def _f1(a, b):
    common = sum((Counter(a) & Counter(b)).values())
    return 0.0 if not common else 2 * common / (len(a) + len(b))


def _run_calls(wires):
    """Execute the arithmetic calls written by the model with the machine's own TWires; the value of each call."""
    from .twires import TWIRES                      # importing the registry registers the minimal TWire set
    values = {}
    for w in wires:
        spec = TWIRES.get(w.type)
        if spec is None or getattr(spec, 'pure', None) is None:
            continue
        args = []
        for k, kind, v in w.slots:
            if kind == REF:
                args.append(values.get(v))
            elif kind == STR:
                try:
                    args.append(float(v))
                except ValueError:
                    args.append(None)
        if len(args) == 2 and None not in args:
            values[w.id] = spec.pure(*args)
    return values


def evaluate(data, folder, limit=300, split='test'):
    from . import textdata
    model, vocab, config = load(folder)
    report = {}
    for task in sorted(set(config['tasks']) | ({'continue'} if 'document' in config['tasks'] else set())
                       | ({'reply'} if 'dialogue' in config['tasks'] else set())):
        rows = textdata.load(data, task=task, split=split)[:limit]
        if task in ('document', 'dialogue'):
            continue
        m = {'rows': len(rows), 'exact': 0, 'valid': 0, 'literal_f1': 0.0, 'answer_right': 0, 'by_calls': 0, 'ms': 0.0,
             'order': 0}
        for row in rows:
            src, tgt, offset = pair(row)
            if len(src) + len(tgt) + 3 > model.longest:
                m['rows'] -= 1
                continue
            t0 = time.time()
            words = None
            if task == 'realize':
                words = Counter(t for t in src if t not in wireseq.SPECIAL and not t.startswith(('T:', 'K:', 'A:', 'P:')))
            out = generate(model, vocab, src, most=len(tgt) * 2 + 16, words=words)
            m['ms'] += (time.time() - t0) * 1000
            m['exact'] += out == tgt
            if task == 'realize':
                m['valid'] += 1
                said = wireseq.words(wireseq.join(out[1:]))
                m['literal_f1'] += _f1(said, wireseq.words(row['text']))
                plain = lambda ws: [w for w in ws if w[0].isalnum()]
                m['order'] += plain(said) == plain(wireseq.words(row['text']))
            else:
                wires, problems = wireseq.tokens_to_wires(out, offset or 0)
                gold, _ = wireseq.tokens_to_wires(tgt, offset or 0)
                m['valid'] += bool(wires) and not problems
                m['literal_f1'] += _f1(_literal_words(wires), _literal_words(gold))
                if task == 'explain':
                    halts = [w for w in wires if w.type == 'tool.halt']
                    m['answer_right'] += bool(halts) and halts[-1].get('answer') == row['answer']
                    values = list(_run_calls(wires).values())
                    m['by_calls'] += bool(values) and abs(values[-1] - float(row['answer'])) < 1e-6
        n = max(1, m['rows'])
        report[task] = {'rows': m['rows'], 'exact %': round(100 * m['exact'] / n, 1), 'well formed tokens %': round(100 * m['valid'] / n, 1),
                        'literal F1 %': round(100 * m['literal_f1'] / n, 1), 'ms per row': round(m['ms'] / n)}
        if task == 'realize':
            report[task]['same words in the same order %'] = round(100 * m['order'] / n, 1)
        if task == 'explain':
            report[task]['answer right %'] = round(100 * m['answer_right'] / n, 1)
            report[task]['last call gives the answer %'] = round(100 * m['by_calls'] / n, 1)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('command', choices=['train', 'eval'])
    ap.add_argument('--data', required=True)
    ap.add_argument('--tasks', default='realize,document,explain')
    ap.add_argument('--size', default='tiny', choices=sorted(SIZES))
    ap.add_argument('--out')
    ap.add_argument('--model')
    ap.add_argument('--epochs', type=int, default=10)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--limit', type=int)
    ap.add_argument('--init', help='a trained model to start from (fine-tuning)')
    ap.add_argument('--replay', help='datasets learned before, mixed in so the model does not forget them')
    ap.add_argument('--replay-tasks', help='which of their tasks (default: --tasks)')
    ap.add_argument('--replay-share', type=float, default=0.5, help='their share of the rows trained on')
    a = ap.parse_args()
    if torch is None:
        raise SystemExit('PyTorch is needed: pip install torch')
    if a.command == 'train':
        train(a.data, set(a.tasks.split(',')), a.size, a.out, epochs=a.epochs, seed=a.seed, limit=a.limit, init=a.init,
              replay=a.replay, replay_tasks=a.replay_tasks and set(a.replay_tasks.split(',')), replay_share=a.replay_share)
    else:
        print(json.dumps({name: evaluate(name, a.model, limit=a.limit or 300) for name in a.data.split(',')}, indent=1))


if __name__ == '__main__':
    main()
