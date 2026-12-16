#!/usr/bin/env python3
"""E7: wires as VSA points, and the next call as the nearest legal point.

The question (the owner's, 2026-12-13): can the whole machine be reduced to predicting the next point of a
vector-symbolic space, wires and circuits being points? This experiment answers it on the micro-world of E1,
with the same problems, the same circuits read by soplang-nlu and the same verified traces, against the
baseline model M0.

The encoder is generic: it knows no wire type and no key name. Every symbol (a type, a key, a string value) is
a random bipolar vector of D components, fixed by a hash of the symbol. A wire is the sum of its type and of
every key bound (multiplied component by component) to its value; a value that is a reference is the encoding
of the wire it refers to, one level less deep; a wire also carries, bound to the inverse of the key, the wires
that refer to it. Numbers written in digits are one symbol, `#number`, so that no value is learned.

  state S        the sum of every wire the machine holds: working memory (the circuit, the numbers) and the
                 calls made so far
  a call C       the TWire's symbol, plus each parameter's key bound to the TWire and to the encoding of the
                 wire it passes, plus the two parameters bound together
  the model      P = a + b * S: a point predicted from the state (2D weights, a and b)
  the decision   among the calls the contracts allow now (the machine's menu), the one nearest to P (dot
                 product); training is softmax regression over the menu, on the steps of verified traces

Two models are compared with M0:

  vsa-next       P is predicted at every step from the current state: the next point
  vsa-plan       the whole plan is predicted at once, from the initial state: one point per step position k,
                 P_k = a_k + b_k * S0, kept as a single plan vector  sum_k pi_k * P_k  (pi_k a random bipolar
                 position vector). At step k the point is read back as pi_k * plan (the other positions add
                 noise) and decoded against the legal calls of that moment. Also reported without the noise
                 (`vsa-plan, positions apart`), to separate what the single vector costs.

    python3 experiments/e7_vsa/run.py [--seed 1] [--dim 1024] [--out results.json]
"""
import argparse
import hashlib
import json
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'e1_toy'))
from wirevm import search, toy                                    # noqa: E402
from wirevm.sop import REF                                        # noqa: E402
import run as e1                                                  # noqa: E402  (E1's data preparation)

NAMES = list(e1.CORE) + ['tool.halt', 'tool.kb-find']
LEFT_OUT = ('mul_sub', 'sub_mul', 'add_div', 'two_mul_add', 'dozen_sub')


# ---- the encoder: generic over wire types and keys ---------------------------------------------------------
class Encoder:
    def __init__(self, dim, depth=3):
        self.dim, self.depth, self.atoms = dim, depth, {}

    def atom(self, symbol):
        v = self.atoms.get(symbol)
        if v is None:
            seed = int(hashlib.sha256(symbol.encode()).hexdigest()[:16], 16)
            v = np.random.default_rng(seed).choice(np.array([-1.0, 1.0], dtype=np.float32), self.dim)
            self.atoms[symbol] = v
        return v

    def level(self, name, x, lo, hi, steps=32):
        """A point for a magnitude: neighbouring levels share most components, so similar magnitudes give
        similar points (a level code, the usual VSA encoding of a scalar)."""
        base, top = self.atom(name + ':lo'), self.atom(name + ':hi')
        f = min(max((x - lo) / (hi - lo), 0.0), 1.0)
        mask = np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)).random(self.dim) < f
        return np.where(mask, top, base)

    def value(self, text):
        t = str(text).replace(',', '')
        try:
            x = float(t)
        except ValueError:
            return self.atom('v:' + str(text).lower())
        return self.atom('#number') + self.level('#magnitude', np.log10(abs(x) + 1e-9), -2, 6)

    def unit(self, v):
        """Scaled to the norm of an atom (sqrt D), so that a nested wire weighs as much as a symbol."""
        n = float(np.linalg.norm(v))
        return v * (np.sqrt(self.dim) / n) if n else v

    def state_index(self, vm):
        """Every wire the machine holds, working memory and the calls it made (vm.trace), by id; and for each
        wire the wires that refer to it."""
        self.wires = dict(vm.wmem)
        self.wires.update({c.id: c for c in vm.trace})
        self.position = {i: n for n, i in enumerate(self.wires)}
        incoming = {}
        for w in self.wires.values():
            for key, kind, val in w.slots:
                if kind == REF and val in self.wires:
                    incoming.setdefault(val, []).append((key, w))
        return incoming

    def shallow(self, w):
        v = self.atom('t:' + w.type).copy()
        for key, kind, val in w.slots:
            if kind != REF:
                v += self.atom('k:' + key) * self.value(val)
        return self.unit(v)

    def wire(self, vm, wid, depth, incoming, memo):
        got = memo.get((wid, depth))
        if got is not None:
            return got
        w = self.wires[wid]
        v = self.atom('t:' + w.type).copy()
        for key, kind, val in w.slots:
            role = self.atom('k:' + key)
            if kind == REF and val in self.wires:
                v += role * (self.wire(vm, val, depth - 1, incoming, memo) if depth > 0 else self.atom('t:' + self.wires[val].type))
            else:
                v += role * self.value(val)
        if wid in self.position:                         # where the wire stands in memory (text order)
            v += self.atom('k:#position') * self.level('#position', self.position[wid], 0, 60)
        if depth > 0:
            for key, other in incoming.get(wid, []):
                v += self.atom('i:' + key) * self.wire(vm, other.id, depth - 1, {}, {})
        v = self.unit(v)
        memo[(wid, depth)] = v
        return v

    def encode(self, vm):
        """(calls, C, S): the legal calls, their points (rows of C), and the state point."""
        incoming, memo = self.state_index(vm), {}
        S = self.unit(sum(self.wire(vm, i, 1, incoming, memo) for i in self.wires))
        calls = vm.candidates(NAMES)
        C = np.empty((len(calls), self.dim), dtype=np.float32)
        for n, (name, params) in enumerate(calls):
            tool = self.atom('call:' + name)
            parts = [self.wire(vm, wid, self.depth, incoming, memo) for wid in params.values()]
            v = tool.copy()
            for key, part in zip(params, parts):           # each parameter, bound to its role in this TWire
                v += tool * self.atom('p:' + key) * part
            if len(parts) == 2:                            # the two parameters together
                v += tool * self.atom('p:pair') * parts[0] * parts[1]
            C[n] = self.unit(v)
        return calls, C, S


# ---- the models -------------------------------------------------------------------------------------------
class NextPoint:
    """P = a + b * S, decoded against the legal calls."""

    def __init__(self, dim, positions=1, seed=0):
        self.a = np.zeros((positions, dim), dtype=np.float32)
        self.b = np.zeros((positions, dim), dtype=np.float32)
        self.rng = np.random.default_rng(seed)

    def point(self, S, k=0):
        k = min(k, self.a.shape[0] - 1)
        return self.a[k] + self.b[k] * S

    @staticmethod
    def probabilities(C, P):
        s = C @ P / np.sqrt(C.shape[1])
        s -= s.max()
        e = np.exp(s)
        return e / e.sum()

    def fit(self, examples, epochs=10, rate=0.5):
        """examples: [(C, S, gold index, position)]."""
        for epoch in range(epochs):
            step = rate / (1 + 0.5 * epoch)
            for i in self.rng.permutation(len(examples)):
                C, S, gold, k = examples[i]
                C = C.astype(np.float32)
                p = self.probabilities(C, self.point(S, k))
                p[gold] -= 1.0
                g = (C.T @ p) / np.sqrt(C.shape[1])
                k = min(k, self.a.shape[0] - 1)
                self.a[k] -= step * g
                self.b[k] -= step * g * S
        return self


class Learned:
    """A small learned decoder: score(call) = v . relu(W [C ; C*X]), X the state point (the current one, or for
    a plan the initial one bound to the step's position vector). Softmax over the legal calls, trained by Adam."""

    def __init__(self, dim, hidden=256, positions=1, seed=0):
        r = np.random.default_rng(seed)
        self.W = (r.standard_normal((2 * dim, hidden)) / np.sqrt(2 * dim)).astype(np.float32)
        self.c = np.zeros(hidden, dtype=np.float32)
        self.v = (r.standard_normal(hidden) / np.sqrt(hidden)).astype(np.float32)
        self.pi = r.choice(np.array([-1.0, 1.0], dtype=np.float32), (positions, dim))
        self.positions, self.rng = positions, r
        self.m = [np.zeros_like(x) for x in (self.W, self.c, self.v)]
        self.u = [np.zeros_like(x) for x in (self.W, self.c, self.v)]
        self.t = 0

    def state(self, S, k=0):
        return S if self.positions == 1 else self.pi[min(k, self.positions - 1)] * S

    def forward(self, C, X):
        inp = np.concatenate([C, C * X], axis=1) / np.sqrt(C.shape[1])
        h = np.maximum(inp @ self.W + self.c, 0.0)
        return inp, h, h @ self.v

    def scores(self, C, S, k=0):
        return self.forward(C, self.state(S, k))[2]

    def fit(self, examples, epochs=12, rate=1e-3, batch=8):
        params = [self.W, self.c, self.v]
        for epoch in range(epochs):
            order = self.rng.permutation(len(examples))
            for start in range(0, len(order), batch):
                grads = [np.zeros_like(x) for x in params]
                for i in order[start:start + batch]:
                    C, S, gold, k = examples[i]
                    inp, h, s = self.forward(C.astype(np.float32), self.state(S, k))
                    p = np.exp(s - s.max())
                    p /= p.sum()
                    p[gold] -= 1.0
                    dh = np.outer(p, self.v) * (h > 0)
                    grads[0] += inp.T @ dh
                    grads[1] += dh.sum(axis=0)
                    grads[2] += h.T @ p
                self.t += 1
                for x, g, m, u in zip(params, grads, self.m, self.u):
                    m *= 0.9
                    m += 0.1 * g
                    u *= 0.999
                    u += 0.001 * g * g
                    x -= rate * (m / (1 - 0.9 ** self.t)) / (np.sqrt(u / (1 - 0.999 ** self.t)) + 1e-8)
        return self


def examples_of(enc, item, expr, plan):
    out, state = [], {}

    def on_step(vm, name, params):
        calls, C, S = enc.encode(vm)
        if 'S0' not in state:
            state['S0'] = S
        k = len(out)
        out.append((C.astype(np.float16), state['S0'] if plan else S, calls.index((name, params)), k))
    try:
        search.replay(e1.machine(item['p']), search.compile_trace(expr, item['leaves'], item['order']), on_step)
    except ValueError:
        return None
    return out


def solve(enc, model, p, plan, max_steps=8):
    vm = e1.machine(p)
    S0 = None
    for k in range(max_steps):
        if vm.halted:
            break
        calls, C, S = enc.encode(vm)
        if not calls:
            break
        if S0 is None:
            S0 = S
        X = S0 if plan else S
        if isinstance(model, Learned):
            best = int(np.argmax(model.scores(C, X, k)))
        else:
            best = int(np.argmax(C @ model.point(X)))
        name, params = calls[best]
        try:
            vm.step(vm.call(name, **params))
        except Exception:
            break
    return vm.answer if vm.halted else None


def solved_share(enc, model, problems, plan):
    right, by = 0, {}
    t0 = time.time()
    for p in problems:
        got = solve(enc, model, p, plan)
        ok = isinstance(got, float) and search.close(got, p['answer'])
        right += ok
        f = by.setdefault(p['family'], [0, 0])
        f[0] += ok
        f[1] += 1
    return (round(100 * right / max(len(problems), 1), 1), {k: round(100 * a / b, 1) for k, (a, b) in sorted(by.items())},
            round(1000 * (time.time() - t0) / max(len(problems), 1), 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--train', type=int, default=600)
    ap.add_argument('--test', type=int, default=400)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--dim', type=int, default=1024)
    ap.add_argument('--hidden', type=int, default=256)
    ap.add_argument('--epochs', type=int, default=12)
    ap.add_argument('--out')
    args = ap.parse_args()
    rng = random.Random(args.seed)
    t0 = time.time()
    data = toy.dataset(args.train + args.test, args.seed)
    train_set, test_set = data[:args.train], data[args.train:]
    test_texts = {p['text'] for p in test_set}
    train_set = [p for p in train_set if p['text'] not in test_texts]
    items = [e1.prepare(p, rng) for p in train_set]
    traces = {'reference': [i['gold'] for i in items],
              'steps+twin': [search.by_steps(i['leaves'], i['steps'], rng, twins=i['twins'][:1]) for i in items]}
    enc = Encoder(args.dim)
    positions = 6
    report = {'seed': args.seed, 'dim': args.dim, 'train': len(items), 'test': len(test_set), 'models': {}}

    def train_models(kept, chosen):
        nxt = [x for i, e in zip(kept, chosen) if e is not None for x in (examples_of(enc, i, e, False) or [])]
        pln = [x for i, e in zip(kept, chosen) if e is not None for x in (examples_of(enc, i, e, True) or [])]
        m0, _ = e1.train(kept, chosen, args.seed)
        return {'M0': (m0, None),
                'vsa-linear': (NextPoint(args.dim, 1, args.seed).fit(nxt, rate=8, epochs=20), False),
                'vsa-next': (Learned(args.dim, args.hidden, 1, args.seed).fit(nxt, epochs=args.epochs), False),
                'vsa-plan': (Learned(args.dim, args.hidden, positions, args.seed).fit(pln, epochs=args.epochs), True)}, len(nxt)

    for how, chosen in traces.items():
        models, steps = train_models(items, chosen)
        out = report['models'].setdefault(how, {'training_steps': steps})
        for name, (model, plan) in models.items():
            if name == 'M0':
                right, _, fam = e1.solved(model, test_set)
                share, ms = round(100 * right / len(test_set), 1), None
            else:
                share, fam, ms = solved_share(enc, model, test_set, plan)
            out[name] = {'unseen_solved': share, 'by_family': fam, 'ms_per_problem': ms}
            print(f'{how:10s} {name:12s} unseen solved {share:5.1f}%', flush=True)

    report['family_left_out'] = {}
    for fam in LEFT_OUT:
        kept = [i for i in items if i['p']['family'] != fam]
        models, _ = train_models(kept, [i['gold'] for i in kept])
        held = [p for p in test_set if p['family'] == fam]
        row = {'problems': len(held)}
        for name, (model, plan) in models.items():
            if name == 'M0':
                right, _, _ = e1.solved(model, held)
                row[name] = round(100 * right / max(len(held), 1), 1)
            else:
                row[name] = solved_share(enc, model, held, plan)[0]
        report['family_left_out'][fam] = row
        print(f'left out {fam:12s} ' + '  '.join(f'{k} {v}' for k, v in row.items()), flush=True)
    report['seconds'] = round(time.time() - t0, 1)
    print(f"{report['seconds']} s")
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
