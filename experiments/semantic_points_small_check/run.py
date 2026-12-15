"""Semantic-points, small check: build points per arm, train a small predictor of the next turn's point, rank the
true reply among 99 other replies of the held-out module. CPU only.

  python3 -I run.py ARM [--objective rank|regress] [--epochs 6] [--tag name]
  ARM: id | wn | co | wnco | bag-id | bag-wnco
"""
import os, sys, pickle, json, math, time, argparse, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import points as P

ap = argparse.ArgumentParser()
ap.add_argument('arm')
ap.add_argument('--objective', default='rank')
ap.add_argument('--epochs', type=int, default=6)
ap.add_argument('--tag', default='')
ap.add_argument('--frames', default='')
ap.add_argument('--context', type=int, default=4)
ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--load', default='', help='evaluate this saved model, no training')
ap.add_argument('--code', type=int, default=0, help='learn a projection of every point onto this many dimensions and predict there')
a = ap.parse_args()
torch.manual_seed(a.seed); torch.set_num_threads(int(os.environ.get('SP_THREADS', '2')))
OUT = os.environ.get('SP_OUT', 'out').rstrip('/') + '/'
a.frames = a.frames or OUT + 'frames.pkl'
tag = a.tag or (a.arm + ('' if a.objective == 'rank' else '-' + a.objective))
log = lambda *x: print(*x, flush=True)
t0 = time.time()
data = pickle.load(open(a.frames, 'rb'))
bag = a.arm.startswith('bag-')
mode = a.arm.replace('bag-', '')

# ---- vocabulary and sense vectors (counts use training sentences only) ----
vocab, atoms, roles, train_sents = set(), set(), set(), []
for part in ('train', 'test'):
    for _, turns in data[part]:
        for _, _, sents in turns:
            for terms in sents:
                ls = []
                for w, role, kind, value in terms:
                    roles.add(role)
                    if kind == 'w':
                        vocab.add(value); ls.append(value[0])
                    elif kind == 'a':
                        atoms.add(value)
                if part == 'train' and ls:
                    train_sents.append(ls)
roles.add('BAG')
vocab = sorted(vocab)
wn = co = None
if mode in ('wn', 'wnco'):
    wn, n = P.wordnet_vectors(vocab); log('wordnet senses for', n, 'of', len(vocab))
if mode in ('co', 'wnco'):
    co, n = P.cooccurrence_vectors(train_sents, vocab); log('co-occurrence vectors for', n, 'lemmas')
table = P.Table(vocab, sorted(atoms), sorted(roles), mode, wn, co)
log('table', table.W.shape, round(time.time() - t0), 's')

# ---- points of every turn, in both views (speaker is the replier / is the other one) ----
def build(part):
    same, other, meta, convs = [], [], [], []
    for item, turns in data[part]:
        ids = []
        for role, text, sents in turns:
            idx = P.index_turn(sents, table, bag)
            ids.append(len(same))
            same.append(P.turn_vector(idx, table, False)); other.append(P.turn_vector(idx, table, True))
            meta.append((role, text))
        convs.append(ids)
    return np.stack(same), np.stack(other), meta, convs

def examples(convs, meta, k):
    ctx, flag, tgt = [], [], []
    for ids in convs:
        for t in range(1, len(ids)):
            c = ids[max(0, t - k):t]
            f = [1 if meta[i][0] == meta[ids[t]][0] else 2 for i in c]
            pad = k - len(c)
            ctx.append([0] * pad + c); flag.append([0] * pad + f); tgt.append(ids[t])
    return np.asarray(ctx), np.asarray(flag), np.asarray(tgt)

Vs, Vo, meta, convs = build('train'); log('train points', Vs.shape, round(time.time() - t0), 's')
Ts, To, tmeta, tconvs = build('test'); log('test points', Ts.shape, round(time.time() - t0), 's')
del data
import gc; gc.collect()
ctx, flag, tgt = examples(convs, meta, a.context)
tctx, tflag, ttgt = examples(tconvs, tmeta, a.context)
log('examples', len(tgt), 'test', len(ttgt))

def gather(S, O, c, f):
    x = np.where((f == 1)[..., None], S[c], O[c]) * (f > 0)[..., None]
    return torch.from_numpy(x.astype(np.float32)) * math.sqrt(P.D)

# ---- fixed test panel: 5,000 examples, 99 distractor turns each with a different text ----
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower()).strip()
rng = np.random.default_rng(20261215)
pick = rng.choice(len(ttgt), size=min(5000, len(ttgt)), replace=False)
texts = np.array([norm(m[1]) for m in tmeta])
cands = np.zeros((len(pick), 100), dtype=np.int64)
for n, e in enumerate(pick):
    cands[n, 0] = ttgt[e]
    got = 1
    while got < 100:
        j = int(rng.integers(len(tmeta)))
        if texts[j] != texts[ttgt[e]] and len(texts[j]) > 0:
            cands[n, got] = j; got += 1

conv_of = {}
for ids in tconvs:
    for i in ids:
        conv_of[i] = ids

def same_conversation(q, leave_out_context=False):
    """Harder panel: the true reply against the other turns of its own conversation (context turns included).
    With leave_out_context the turns the model was shown are not candidates, and the rates are over the examples
    that still have at least one other candidate."""
    hits, chance, used = 0, 0.0, 0
    for n, e in enumerate(pick):
        shown = set(tctx[e][tflag[e] > 0].tolist()) if leave_out_context else ()
        others = [i for i in conv_of[ttgt[e]] if i != ttgt[e] and texts[i] != texts[ttgt[e]] and i not in shown]
        if not others:
            continue
        used += 1
        hits += float(q[n] @ Ts[ttgt[e]]) > float((Ts[others] @ q[n]).max())
        chance += 1 / (len(others) + 1)
    if leave_out_context:
        return {'first %': round(100 * hits / used, 2), 'chance %': round(100 * chance / used, 2), 'examples': used}
    return {'first %': round(100 * hits / len(pick), 2), 'chance %': round(100 * chance / len(pick), 2)}

def rank_metrics(scores):
    """scores [n,100], column 0 is the true reply. Ties count against us."""
    r = (scores[:, 1:] >= scores[:, :1]).sum(1) + 1
    return {'first %': round(100 * float((r == 1).mean()), 2), 'top5 %': round(100 * float((r <= 5).mean()), 2),
            'mrr': round(float((1 / r).mean()), 4)}, (r == 1)

def cand_scores(q):
    """cosine of each query row with its 100 candidates (as the replier would say them), in chunks."""
    out = np.zeros((len(q), 100), dtype=np.float32)
    for i in range(0, len(q), 250):
        out[i:i + 250] = np.einsum('nd,ncd->nc', q[i:i + 250], Ts[cands[i:i + 250]])
    return out
results = {'arm': a.arm, 'objective': a.objective, 'train_examples': int(len(tgt)), 'test_examples': int(len(pick)),
           'vocab': len(vocab), 'seconds_build': round(time.time() - t0)}
# no learning: the reply nearest to the last turn, and to the mean of the context
last = np.where((tflag[pick, -1] == 1)[:, None], Ts[tctx[pick, -1]], To[tctx[pick, -1]])
m, hit_last = rank_metrics(cand_scores(last)); results['nearest to last turn'] = m
results['nearest to last turn, same conversation'] = same_conversation(last)
xm = gather(Ts, To, tctx[pick], tflag[pick]).sum(1).numpy()
m, _ = rank_metrics(cand_scores(xm)); results['nearest to context mean'] = m
log(results)

# ---- the predictor ----
class Predictor(nn.Module):
    def __init__(self, width=384, layers=2, k=4, code=0):
        super().__init__()
        self.inp = nn.Linear(P.D, width); self.flag = nn.Embedding(3, width); self.pos = nn.Embedding(k, width)
        layer = nn.TransformerEncoderLayer(width, 4, width * 2, dropout=0.1, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.out = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, code or P.D))
        self.proj = nn.Linear(P.D, code, bias=False) if code else None   # the learned legend: point -> code
        self.scale = nn.Parameter(torch.tensor(math.log(1 / 0.07)))
    def forward(self, x, f):
        h = self.inp(x) + self.flag(f) + self.pos(torch.arange(x.shape[1]))
        h = self.enc(h, src_key_padding_mask=(f == 0))
        return F.normalize(self.out(h[:, -1]), dim=-1)

net = Predictor(k=a.context, code=a.code)
results['parameters'] = sum(p.numel() for p in net.parameters())
if a.load:
    net.load_state_dict(torch.load(a.load)); a.epochs = 0
steps = max(1, a.epochs * (len(tgt) // 512))
opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=0.01)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=steps, pct_start=0.05)
order_rng = np.random.default_rng(a.seed)
step, t1 = 0, time.time()
for epoch in range(a.epochs):
    order = order_rng.permutation(len(tgt)); total = 0.0; net.train()
    for b in range(len(tgt) // 512):
        i = order[b * 512:(b + 1) * 512]
        x, f, y = gather(Vs, Vo, ctx[i], flag[i]), torch.from_numpy(flag[i]), torch.from_numpy(Vs[tgt[i]].astype(np.float32))
        p = net(x, f)
        if a.objective == 'rank':
            yc = F.normalize(net.proj(y * math.sqrt(P.D)), dim=-1) if a.code else y
            logits = net.scale.exp().clamp(max=100) * p @ yc.T
            same = (y @ y.T > 0.999) & ~torch.eye(len(i), dtype=torch.bool)   # the same reply elsewhere in the batch
            loss = F.cross_entropy(logits.masked_fill(same, -1e4), torch.arange(len(i)))
        else:
            loss = (1 - (p * y).sum(-1)).mean()
        opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        total += loss.item(); step += 1
    log('epoch', epoch + 1, 'loss', round(total / (len(tgt) // 512), 4), round(time.time() - t1), 's')
net.eval()
if a.code:
    Wp = net.proj.weight.detach().numpy().astype(np.float32)          # code x D
    def codes(M, idx=None):
        n = len(M) if idx is None else len(idx)
        out = np.zeros((n, a.code), dtype=np.float32)
        for i in range(0, n, 20000):
            z = (M[i:i + 20000] if idx is None else M[idx[i:i + 20000]]).astype(np.float32) @ Wp.T
            out[i:i + 20000] = z / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-9)
        return out
    Tfull, Ts = Ts, codes(Ts)                                         # candidates are now compared as codes
with torch.no_grad():
    pred = torch.cat([net(gather(Tfull if a.code else Ts, To, tctx[pick[i:i + 1000]], tflag[pick[i:i + 1000]]), torch.from_numpy(tflag[pick[i:i + 1000]]))
                      for i in range(0, len(pick), 1000)])
    m, hit = rank_metrics(cand_scores(pred.numpy())); results['predicted'] = m
    results['predicted, same conversation'] = same_conversation(pred.numpy())
    results['predicted, same conversation, shown turns left out'] = same_conversation(pred.numpy(), True)
    results['cosine to the true reply'] = round(float((pred.numpy() * Ts[cands[:, 0]]).sum(-1).mean()), 4)
results['seconds_train'] = round(time.time() - t1)
np.save(OUT + f'hits-{tag}.npy', hit); np.save(OUT + f'hits-last-{tag}.npy', hit_last)
json.dump(results, open(OUT + f'result-{tag}.json', 'w'), indent=1)
log(json.dumps(results, indent=1))
if a.load:
    sys.exit(0)

if a.code:
    # ---- the legend: axes of the learned code ordered by spread over real replies, how well each is predicted,
    #      and the real replies at both ends of each axis ----
    torch.save(net.state_dict(), OUT + f'model-{tag}.pt')
    bank_text = {}
    for i, (role, text) in enumerate(meta):
        if 3 <= len(text) <= 90:
            bank_text.setdefault(norm(text), i)
    bank = np.fromiter(bank_text.values(), dtype=np.int64)
    B = codes(Vs, bank)
    mu = B.mean(0)
    _, S, Vt = np.linalg.svd(B - mu, full_matrices=False)
    Br = (B - mu) @ Vt.T
    pr, tr = (pred.numpy() - mu) @ Vt.T, (Ts[cands[:, 0]] - mu) @ Vt.T
    axes = []
    for j in range(a.code):
        o = np.argsort(Br[:, j])
        axes.append({'axis': j + 1, 'share of spread %': round(float(100 * S[j] ** 2 / (S ** 2).sum()), 1),
                     'predicted vs true, correlation': round(float(np.corrcoef(pr[:, j], tr[:, j])[0, 1]), 3),
                     'high': [meta[bank[i]][1] for i in o[::-1][:8]], 'low': [meta[bank[i]][1] for i in o[:8]]})
    q = pred[:12].numpy()
    top = np.argsort(-(q @ B.T), axis=1)[:, :3]
    shown = [{'context': [tmeta[i][1] for i, f in zip(tctx[pick[n]], tflag[pick[n]]) if f > 0][-2:], 'true reply': tmeta[ttgt[pick[n]]][1],
              'nearest real replies': [meta[bank[j]][1] for j in top[n]]} for n in range(12)]
    json.dump({'code': a.code, 'bank': int(len(bank)), 'axes': axes, 'examples': shown}, open(OUT + f'legend-{tag}.json', 'w'), indent=1)
    sys.exit(0)

# ---- what it would say: nearest real replies of the training modules, for a few test contexts ----
torch.save(net.state_dict(), OUT + f'model-{tag}.pt')
q = pred[:12].numpy().copy()
shown = [(pick[n], [tmeta[i][1] for i, f in zip(tctx[pick[n]], tflag[pick[n]]) if f > 0][-2:], tmeta[ttgt[pick[n]]][1]) for n in range(12)]
del Vo, To, Ts, pred
gc.collect()
bank_text = {}
for i, (role, text) in enumerate(meta):
    if 3 <= len(text) <= 140:
        bank_text.setdefault(norm(text), i)
bank = np.fromiter(bank_text.values(), dtype=np.int64)
best = np.full((12, 3), -1.0); arg = np.zeros((12, 3), dtype=np.int64)
for i in range(0, len(bank), 20000):
    sc = q @ Vs[bank[i:i + 20000]].T
    for n in range(12):
        allv = np.concatenate([best[n], sc[n]]); alli = np.concatenate([arg[n], bank[i:i + 20000]])
        top = np.argsort(-allv)[:3]; best[n], arg[n] = allv[top], alli[top]
lines = [{'context': c, 'true reply': t, 'nearest real replies': [meta[j][1] for j in arg[n]]} for n, (e, c, t) in enumerate(shown)]
json.dump({'bank': int(len(bank)), 'examples': lines}, open(OUT + f'examples-{tag}.json', 'w'), indent=1)
