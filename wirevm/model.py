"""The model: wires as points of a vector space, and the next call as the nearest legal call.

Nothing here is written for a kind of problem, a wire type or a key. The encoder knows three things about data:
strings, references between wires, and numbers written in digits. Everything else is learned from verified
traces. (The earlier model, M0, looked at a hand-written list of hints; it is kept only to reproduce the
earlier experiments, in experiments/baseline_m0/.)

How a wire becomes a point (D components, a vector-symbolic encoding):

  a symbol (a type, a key, a string)  a random vector of +1 and -1, fixed by a hash of the symbol
  a number written in digits          the symbol "#number" plus a level code of its magnitude: close
                                      magnitudes give close points, so sizes can be compared, no value learned
  a wire                              its type, plus each key multiplied component by component with its value
                                      (a reference: the point of the wire referred to, one level less deep);
                                      plus the wires that refer to it, multiplied with the inverse of their key;
                                      plus its position in memory, as a level code
  the state S                         the sum of every wire the machine holds: working memory and the calls made
  a call C                            the TWire's symbol, plus each parameter's key multiplied with the TWire and
                                      with the point of the wire passed, plus the two parameters multiplied

How a call is chosen: the machine lists the calls its contracts allow now (vm.candidates); a small network scores
each from [C ; C * X], X being the state; the scores become probabilities over that list. Only legal calls can
be chosen.

Two ways of choosing, one class:

  step  X is the current state: each call is chosen after seeing what the earlier calls produced
  plan  X is the initial state multiplied with a vector for the step number: every call is chosen from the
        problem as read, before any result is seen (the whole plan at once); results only change the list

    model = Model(plan=False)
    model.fit(model.examples(machine, calls) + ...)
    answer = model.solve(machine)
"""
import hashlib

import numpy as np

from . import search
from .sop import REF
from .twires import TWIRES


class Encoder:
    def __init__(self, dim=1024, depth=3):
        self.dim, self.depth, self.atoms = dim, depth, {}
        self.wires, self.position = {}, {}

    def atom(self, symbol):
        v = self.atoms.get(symbol)
        if v is None:
            seed = int(hashlib.sha256(symbol.encode()).hexdigest()[:16], 16)
            v = np.random.default_rng(seed).choice(np.array([-1.0, 1.0], dtype=np.float32), self.dim)
            self.atoms[symbol] = v
        return v

    def level(self, name, x, lo, hi):
        """A point for a magnitude: neighbouring values share most components."""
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
        return self.atom('#number') + self.level('#magnitude', float(np.log10(abs(x) + 1e-9)), -2, 6)

    def unit(self, v):
        """Scaled to the norm of a symbol, so that a nested wire weighs as much as a symbol."""
        n = float(np.linalg.norm(v))
        return v * (np.sqrt(self.dim) / n) if n else v

    def index(self, vm):
        """Every wire the machine holds (working memory and the calls made) by id, their positions, and for each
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

    def wire(self, wid, depth, incoming, memo):
        got = memo.get((wid, depth))
        if got is not None:
            return got
        w = self.wires[wid]
        v = self.atom('t:' + w.type).copy()
        for key, kind, val in w.slots:
            role = self.atom('k:' + key)
            if kind == REF and val in self.wires:
                v += role * (self.wire(val, depth - 1, incoming, memo) if depth > 0 else self.atom('t:' + self.wires[val].type))
            else:
                v += role * self.value(val)
        if wid in self.position:
            v += self.atom('k:#position') * self.level('#position', self.position[wid], 0, 60)
        if depth > 0:
            for key, other in incoming.get(wid, []):
                v += self.atom('i:' + key) * self.wire(other.id, depth - 1, {}, {})
        v = self.unit(v)
        memo[(wid, depth)] = v
        return v

    def encode(self, vm, names):
        """(calls, C, S): the legal calls of these TWires now, their points (rows of C), and the state point."""
        incoming, memo = self.index(vm), {}
        S = self.unit(sum(self.wire(i, 1, incoming, memo) for i in self.wires))
        calls = vm.candidates(names)
        C = np.empty((len(calls), self.dim), dtype=np.float32)
        for n, (name, params) in enumerate(calls):
            tool = self.atom('call:' + name)
            parts = [self.wire(wid, self.depth, incoming, memo) for wid in params.values()]
            v = tool.copy()
            for key, part in zip(params, parts):
                v += tool * self.atom('p:' + key) * part
            if len(parts) == 2:
                v += tool * self.atom('p:pair') * parts[0] * parts[1]
            C[n] = self.unit(v)
        return calls, C, S


class Model:
    def __init__(self, dim=1024, hidden=128, plan=False, positions=8, names=None, seed=0):
        self.enc = Encoder(dim)
        self.plan, self.positions, self.names = plan, positions, names
        r = np.random.default_rng(seed)
        self.rng = r
        self.W = (r.standard_normal((2 * dim, hidden)) / np.sqrt(2 * dim)).astype(np.float32)
        self.c = np.zeros(hidden, dtype=np.float32)
        self.v = (r.standard_normal(hidden) / np.sqrt(hidden)).astype(np.float32)
        self.pi = r.choice(np.array([-1.0, 1.0], dtype=np.float32), (positions, dim))
        self.adam = [[np.zeros_like(x) for x in (self.W, self.c, self.v)] for _ in range(2)]
        self.t = 0

    # ---- reading the machine ------------------------------------------------------------------------------
    def menu_names(self):
        return sorted(self.names or TWIRES)

    def state(self, S, S0, k):
        if not self.plan:
            return S
        return self.pi[min(k, self.positions - 1)] * S0

    def forward(self, C, X):
        inp = np.concatenate([C, C * X], axis=1) / np.sqrt(C.shape[1])
        h = np.maximum(inp @ self.W + self.c, 0.0)
        return inp, h, h @ self.v

    @staticmethod
    def softmax(s):
        e = np.exp(s - s.max())
        return e / e.sum()

    def choices(self, vm, S0=None, k=None):
        """(calls, probabilities) of the legal calls now. A plan model needs S0, the state of the machine before
        its first call, and k, the step number (taken from the machine's trace when not given)."""
        calls, C, S = self.enc.encode(vm, self.menu_names())
        if not calls:
            return calls, np.zeros(0)
        k = len(vm.trace) if k is None else k
        if self.plan and S0 is None:
            if k:
                raise ValueError('a plan model decides from the initial state: pass S0')
            S0 = S
        return calls, self.softmax(self.forward(C, self.state(S, S0, k))[2])

    def initial_state(self, vm):
        return self.enc.encode(vm, [])[2]

    # ---- learning -------------------------------------------------------------------------------------------
    def examples(self, vm, calls):
        """Replay a verified sequence of calls on the machine (search.replay: results named by their order are
        bound to wires); at each step, what the model sees and which call was made: [(C, X, index of the call)].
        None if a call is not on the list of legal calls."""
        out, first = [], []

        def on_step(machine, name, params):
            got, C, S = self.enc.encode(machine, self.menu_names())
            if not first:
                first.append(S)
            if (name, params) not in got:
                raise LookupError(name)
            out.append((C.astype(np.float16), self.state(S, first[0], len(out)), got.index((name, params))))
        try:
            search.replay(vm, calls, on_step)
        except (LookupError, KeyError, ValueError):
            return None
        return out

    def fit(self, examples, epochs=10, rate=1e-3, batch=8):
        params = [self.W, self.c, self.v]
        m, u = self.adam
        for _ in range(epochs):
            order = self.rng.permutation(len(examples))
            for start in range(0, len(order), batch):
                grads = [np.zeros_like(x) for x in params]
                for i in order[start:start + batch]:
                    C, X, gold = examples[i]
                    inp, h, s = self.forward(C.astype(np.float32), X)
                    p = self.softmax(s)
                    p[gold] -= 1.0
                    dh = np.outer(p, self.v) * (h > 0)
                    grads[0] += inp.T @ dh
                    grads[1] += dh.sum(axis=0)
                    grads[2] += h.T @ p
                self.t += 1
                for x, g, mm, uu in zip(params, grads, m, u):
                    mm *= 0.9
                    mm += 0.1 * g
                    uu *= 0.999
                    uu += 0.001 * g * g
                    x -= rate * (mm / (1 - 0.9 ** self.t)) / (np.sqrt(uu / (1 - 0.999 ** self.t)) + 1e-8)
        return self

    # ---- solving --------------------------------------------------------------------------------------------
    def solve(self, vm, max_steps=10, abstain_below=0.0):
        """Choose and execute calls until tool.halt; the answer, or None (abstained or no answer)."""
        S0 = self.initial_state(vm) if self.plan else None
        for _ in range(max_steps):
            if vm.halted:
                break
            calls, p = self.choices(vm, S0)
            if not calls:
                break
            i = int(np.argmax(p))
            if p[i] < abstain_below:
                return None
            name, params = calls[i]
            try:
                vm.step(vm.call(name, **params))
            except Exception:
                break
        return vm.answer if vm.halted else None

    # ---- the model file -------------------------------------------------------------------------------------
    def save(self, path):
        np.savez_compressed(path, W=self.W, c=self.c, v=self.v, pi=self.pi,
                            settings=np.array([self.enc.dim, self.W.shape[1], int(self.plan), self.positions]),
                            names=np.array(self.names or [], dtype=object))

    @classmethod
    def load(cls, path):
        z = np.load(path, allow_pickle=True)
        dim, hidden, plan, positions = (int(x) for x in z['settings'])
        m = cls(dim, hidden, bool(plan), positions, names=list(z['names']) or None)
        m.W, m.c, m.v, m.pi = z['W'], z['c'], z['v'], z['pi']
        return m
