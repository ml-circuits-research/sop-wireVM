"""ARCHIVE: the first model, M0, kept only to reproduce experiments E1 to E7.

M0 scored each legal call by a weighted sum of hints chosen by hand (the unit a number counts, the verb of its
sentence, its role, which number is larger, whether a number was used, ...). The weights were learned; the list
of hints was not. That list is a hand-written rule about what matters in a problem, so M0 is no longer part of
the machine: wirevm/model.py replaces it, with no hint chosen by hand (docs/specs/DS/DS32-three-architectures.md).
"""
"""The next-TWire model, baseline version: a linear ranker over the calls the machine would accept.

At every step the model sees working memory and scores each valid call (a TWire and its references); the
call with the highest score is executed. This baseline uses hashed symbolic features and trains on a CPU in
seconds. It fixes the interface the larger model keeps (docs/specs/DS/DS04-model.md):

    candidates(vm) -> the valid calls, from the registry's typed signatures (the mask)
    featurize(vm)  -> candidates and a feature matrix
    Policy.choose(vm) -> the next call, or None to abstain

Features describe a number wire by the words around it in the circuit (the head it counts, the verb of its
clause, the markers and neighbours), the question, and the step so far; never the problem's identity.
"""
import json

import numpy as np

from wirevm.twires import TWIRES

PAD = -1
SKIP_QUESTION_WORDS = {'how', 'many', 'much'}


class Featurizer:
    def __init__(self, bits=18, ops=('tool.add', 'tool.sub', 'tool.mul', 'tool.div'), kb=True, width=14, extra=(), facts=False,
                 added=()):
        """ops: the computing TWires (two number wires). kb: offer tool.kb-find. extra: more TWires with one
        parameter that refers to a nominal (an engine, tool.ctx-find, ...), taken from the registry by name.
        facts: tool.halt may also answer with a fact wire. added: computing TWires taught after the model was
        first trained (add())."""
        self.dim = 1 << bits
        self.ops, self.kb, self.width, self.extra, self.facts = list(ops), kb, width, list(extra), facts
        self.vocab = {}
        self.codes = {name: n + 1 for n, name in enumerate(self.ops + ['tool.halt', 'tool.kb-find'] + self.extra)}
        self.added = []
        for name in added:
            self.add(name)

    def add(self, name):
        """Offer one more computing TWire to a model that is already trained. It is numbered after every
        TWire the model knows, so the feature numbers of the old TWires, and with them the trained weights,
        stay valid (wirevm/teach, fine-tuning)."""
        if name not in self.codes:
            self.added.append(name)
            self.codes[name] = len(self.codes) + 1

    def tok(self, s):
        t = self.vocab.get(s)
        if t is None:
            t = self.vocab[s] = len(self.vocab) + 1
        return t

    def h(self, code, slot, x=0, y=0):
        """Feature index; works on numbers and on numpy arrays. A padded entry maps to the dummy index."""
        idx = (code * 1000003 + slot * 7919 + np.asarray(x, dtype=np.int64) * 104729
               + np.asarray(y, dtype=np.int64) * 1299709) % self.dim
        return np.where(np.asarray(x) == PAD, self.dim, idx)

    # ---- what does not change during a run: the circuit of the problem ---------------------------------
    def static(self, vm):
        wires = [w for w in vm.wmem.values() if w.type.startswith('syntax.')]
        cache = getattr(vm, '_static', None)
        if cache is not None and cache['size'] == len(wires):
            return cache                                 # rebuilt only when syntax wires came (e.g. from CTXT)
        clauses = [w for w in wires if w.type == 'syntax.clause']
        relations = [w for w in wires if w.type == 'syntax.relation']
        # sentences: wires tied by references
        group = {w.id: w.id for w in wires}

        def find(i):
            while group[i] != i:
                i = group[i]
            return i
        for w in wires:
            for _, ref in w.refs():
                if ref in group:
                    group[find(ref)] = find(w.id)
        order = {}
        sentence = {}
        for w in wires:
            sentence[w.id] = order.setdefault(find(w.id), len(order))
        question = next((c for c in reversed(clauses) if c.get('form') == 'interrogative'), None)
        qsent = sentence.get(question.id) if question else None
        ctx, verb, unit = {}, {}, {}
        lower = lambda s: s.lower()                                              # noqa: E731

        def deps(n):
            return [lower(d) for d in n.all('dependent') if not d[0].isdigit()]
        for n in wires:
            if n.type != 'syntax.nominal':
                continue
            t = [f'u:{lower(n.get("head", ""))}'] + [f'd:{d}' for d in deps(n)]
            for c in clauses:
                role = 's' if n.id in c.all('subject') else 'c' if n.id in c.all('complement') else None
                if not role:
                    continue
                verb.setdefault(n.id, lower(c.get('verb', '')))
                t += [f'v:{lower(c.get("verb", ""))}', f'role:{role}'] + [f'cm:{lower(m)}' for m in c.all('modifier')]
                for s in c.all('subject'):
                    if s != n.id and s in vm.wmem:
                        t += [f'sd:{d}' for d in deps(vm.wmem[s])]
                for r in relations:
                    if r.get('from') == c.id and r.get('to') in vm.wmem:
                        to = vm.wmem[r.get('to')]
                        t += [f'cr:{lower(r.get("marker", "none"))}', f'ct:{lower(to.get("head", ""))}'] + [f'ctd:{d}' for d in deps(to)]
            for r in relations:
                if r.get('to') == n.id and r.get('from') in vm.wmem:
                    frm = vm.wmem[r.get('from')]
                    t.append(f'mi:{lower(r.get("marker", "none"))}')
                    if frm.type == 'syntax.clause':
                        verb.setdefault(n.id, lower(frm.get('verb', '')))
                        t += [f'v:{lower(frm.get("verb", ""))}', 'role:r']
                    else:
                        t.append(f'fh:{lower(frm.get("head", ""))}')
                if r.get('from') == n.id and r.get('to') in vm.wmem:
                    to = vm.wmem[r.get('to')]
                    t += [f'mo:{lower(r.get("marker", "none"))}', f'th:{lower(to.get("head", ""))}']
            if sentence[n.id] == qsent:
                t.append('inq')
            ctx[n.id] = [self.tok(x) for x in dict.fromkeys(t)][:self.width]
            unit[n.id] = self.tok('u:' + lower(n.get('head', '')))
        q, qhead = [], 0
        if question:
            q += [f'qv:{lower(question.get("verb", ""))}'] + [f'qm:{lower(m)}' for m in question.all('modifier')]
            for key in ('complement', 'subject'):
                for ref in question.all(key):
                    n = vm.wmem[ref]
                    asked = any(lower(d) == 'how' for d in n.all('dependent'))
                    if asked:
                        qhead = self.tok('u:' + lower(n.get('head', '')))
                        q.append(f'qh:{lower(n.get("head", ""))}')
                    q += [f'q{"d" if asked else "s"}:{d}' for d in deps(n) if d not in SKIP_QUESTION_WORDS]
            for r in relations:
                if r.get('from') == question.id and r.get('to') in vm.wmem:
                    to = vm.wmem[r.get('to')]
                    q += [f'qr:{lower(r.get("marker", "none"))}', f'qt:{lower(to.get("head", ""))}'] + [f'qtd:{d}' for d in deps(to)]
        cache = vm._static = {
            'size': len(wires), 'ctx': ctx, 'verb': {k: self.tok('v:' + v) for k, v in verb.items()}, 'unit': unit, 'sentence': sentence,
            'q': np.array([self.tok(x) for x in dict.fromkeys(q)][:self.width] or [PAD], dtype=np.int64), 'qhead': qhead,
            'nominals': [n.id for n in wires if n.type == 'syntax.nominal'], 'dynamic': {},
            'qwords': {lower(v) for w in wires if sentence[w.id] == qsent for _, v in w.strings()},
            'words': {n.id: [self.tok('w:' + lower(v)) for _, v in n.strings() if not v[0].isdigit()][:self.width]
                      for n in wires if n.type == 'syntax.nominal'},
        }
        return cache

    def describe(self, vm, wire, st):
        """(context tokens, unit token, verb token, sentence, kind) of a wire that carries a number."""
        got = st['dynamic'].get(wire.id)
        if got:
            return got
        of, by = wire.get('of'), wire.get('by')
        call = None
        if by:                                       # the call that made it: this run's, or one brought from CTXT
            call = next((t for t in vm.trace if t.id == by), None) or vm.wmem.get(by)
        via = vm.origin.get(wire.id)
        from_ctx = any(t.id == via and t.type == 'tool.ctx-find' for t in vm.trace)
        if wire.type == 'vm.num' and of in st['ctx']:                       # a number of a text (this turn's or earlier)
            toks = st['ctx'][of] + [self.tok('k:q')] + ([self.tok('k:ctx')] if from_ctx else [])
            got = (toks[:self.width], st['unit'][of], st['verb'].get(of, 0), st['sentence'][of], 0)
        elif wire.type == 'vm.num' and call is not None and call.type.startswith('tool.'):   # a derived number
            parts = [self.describe(vm, vm.wmem[ref], st) for _, ref in call.refs() if vm.value(ref) is not None]
            toks = [self.tok('k:r'), self.tok('by:' + call.type)]
            toks += [self.tok(f'au:{p[1]}') for p in parts if p[1]]
            unit = parts[0][1] if parts and all(p[1] == parts[0][1] for p in parts) else 0
            got = (toks[:self.width], unit, 0, max([p[3] for p in parts] or [-1]), 2)
        elif wire.type == 'vm.num':                                         # a number whose origin is not here
            got = ([self.tok('k:ctx')], 0, 0, -1, 1)
        else:                                                               # a number of the knowledge base
            toks = [self.tok('k:kb')] + [self.tok('w:' + v.lower()) for _, v in wire.strings()]
            got = (toks[:self.width], 0, 0, -1, 1)
        st['dynamic'][wire.id] = got
        return got

    # ---- the candidates and their features -----------------------------------------------------------------
    def featurize(self, vm):
        """Returns (calls, M): calls is a list of (twire name, {param: wire id}); M[c] holds the feature
        indices of call c, padded with self.dim."""
        st = self.static(vm)
        nums = vm.numbers()
        desc = [self.describe(vm, w, st) for w in nums]
        m, W = len(nums), self.width
        ctx = np.full((max(m, 1), W), PAD, dtype=np.int64)
        for i, d in enumerate(desc):
            ctx[i, :len(d[0])] = d[0]
        unit = np.array([d[1] for d in desc] or [0], dtype=np.int64)
        verb = np.array([d[2] for d in desc] or [0], dtype=np.int64)
        sent = np.array([d[3] for d in desc] or [0], dtype=np.int64)
        kind = np.array([d[4] for d in desc] or [0], dtype=np.int64)
        value = np.array([vm.value(w.id) for w in nums] or [0.0])
        used_ids = {ref for t in vm.trace for _, ref in t.refs()}
        used = np.array([w.id in used_ids for w in nums] or [False], dtype=np.int64)
        latest = np.zeros(max(m, 1), dtype=np.int64)
        derived = [i for i, d in enumerate(desc) if d[4] == 2]
        if derived:
            latest[derived[-1]] = 1
        t = min(len(vm.trace), 6)
        q, qh = st['q'], st['qhead']
        fits = (unit == qh) & (qh != 0)
        rows, calls = [], []

        ii, jj = np.meshgrid(np.arange(m), np.arange(m), indexing='ij')
        for name in self.ops + self.added:
            if m < 2:
                break
            spec, code = TWIRES[name], self.codes[name]
            keep = (ii < jj) if spec.commutative else (ii != jj)
            a, b = ii[keep], jj[keep]
            n = len(a)
            col = lambda x: np.asarray(x, dtype=np.int64).reshape(n, 1)          # noqa: E731
            with np.errstate(divide='ignore', invalid='ignore'):
                whole = (value[b] != 0) & (np.abs(np.mod(value[a], np.where(value[b] == 0, 1, value[b]))) < 1e-9)
            block = np.concatenate([
                np.broadcast_to(self.h(code, 0), (n, 1)), np.broadcast_to(self.h(code, 1, t), (n, 1)),
                self.h(code, 2, ctx[a]), self.h(code, 3, ctx[b]), np.broadcast_to(self.h(code, 4, q), (n, len(q))),
                col(self.h(code, 5, (unit[a] == unit[b]) & (unit[a] != 0))), col(self.h(code, 6, a < b)),
                col(self.h(code, 7, value[a] > value[b])), col(self.h(code, 8, whole)),
                col(self.h(code, 9, kind[a] * 4 + kind[b])), col(self.h(code, 10, used[a] * 2 + used[b])),
                col(self.h(code, 11, sent[a] == sent[b])), col(self.h(code, 12, fits[a] * 2 + fits[b])),
                col(self.h(code, 13, verb[a], verb[b])), col(self.h(code, 14, unit[a], unit[b])),
                col(self.h(code, 15, np.minimum(np.abs(sent[a] - sent[b]), 3))), col(self.h(code, 16, latest[a] * 2 + latest[b])),
                self.h(code, 17, q.reshape(1, -1), verb[a].reshape(-1, 1)), self.h(code, 18, q.reshape(1, -1), verb[b].reshape(-1, 1)),
            ], axis=1)
            rows.append(block)
            calls += [(name, {'a': nums[x].id, 'b': nums[y].id}) for x, y in zip(a.tolist(), b.tolist())]
        if m:
            code = self.codes['tool.halt']
            idle = min(int(((kind == 0) & (used == 0) & fits).sum()), 3)
            col = lambda x: np.asarray(x, dtype=np.int64).reshape(m, 1)          # noqa: E731
            block = np.concatenate([
                np.broadcast_to(self.h(code, 0), (m, 1)), np.broadcast_to(self.h(code, 1, t), (m, 1)),
                self.h(code, 2, ctx[:m]), np.broadcast_to(self.h(code, 4, q), (m, len(q))), col(self.h(code, 9, kind[:m])),
                col(self.h(code, 10, used[:m])), col(self.h(code, 12, fits[:m])), col(self.h(code, 16, latest[:m])),
                np.broadcast_to(self.h(code, 19, idle), (m, 1)), col(self.h(code, 20, idle, latest[:m])),
            ], axis=1)
            rows.append(block)
            calls += [('tool.halt', {'answer': w.id}) for w in nums]
        if self.kb and vm.kb is not None:
            asked = {t.get('about') for t in vm.trace if t.type == 'tool.kb-find'}
            noms = [i for i in st['nominals'] if i not in asked]
            if noms:
                code = self.codes['tool.kb-find']
                words = np.full((len(noms), W), PAD, dtype=np.int64)
                for r, i in enumerate(noms):
                    words[r, :len(st['words'][i])] = st['words'][i]
                k = len(noms)
                has = int(any(d[4] == 1 for d in desc))
                block = np.concatenate([
                    np.broadcast_to(self.h(code, 0), (k, 1)), np.broadcast_to(self.h(code, 1, t), (k, 1)),
                    self.h(code, 2, words), np.broadcast_to(self.h(code, 4, q), (k, len(q))),
                    np.broadcast_to(self.h(code, 21, has), (k, 1)),
                ], axis=1)
                rows.append(block)
                calls += [('tool.kb-find', {'about': i}) for i in noms]
        for name in self.extra:                      # a TWire with one parameter that refers to a nominal
            key = TWIRES[name].params[0][0]
            asked = {c.get(key) for c in vm.trace if c.type == name}
            noms = [i for i in st['nominals'] if i not in asked]
            if not noms:
                continue
            code, k = self.codes[name], len(noms)
            words = np.full((k, W), PAD, dtype=np.int64)
            around = np.full((k, W), PAD, dtype=np.int64)
            for r, i in enumerate(noms):
                words[r, :len(st['words'][i])] = st['words'][i]
                around[r, :len(st['ctx'][i])] = st['ctx'][i]
            block = np.concatenate([
                np.broadcast_to(self.h(code, 0), (k, 1)), np.broadcast_to(self.h(code, 1, t), (k, 1)),
                self.h(code, 2, words), self.h(code, 3, around), np.broadcast_to(self.h(code, 4, q), (k, len(q))),
                np.broadcast_to(self.h(code, 21, int(bool(vm.facts()))), (k, 1)),
            ], axis=1)
            rows.append(block)
            calls += [(name, {key: i}) for i in noms]
        if self.facts:                               # tool.halt on a fact: what kind it is and how it fits the question
            code = self.codes['tool.halt']
            for w in vm.facts():
                via = vm.origin.get(w.id, 'problem')
                by = next((c.type for c in vm.trace if c.id == via), 'problem')
                feats = [self.h(code, 30), self.h(code, 1, t), self.h(code, 31, self.tok('ft:' + w.type)),
                         self.h(code, 32, self.tok('by:' + by)),
                         self.h(code, 33, int(w.type.rsplit('.', 1)[-1].lower() in st['qwords']))]
                for key, _, value in w.slots:
                    feats.append(self.h(code, 34, self.tok('fk:' + key), int(str(value).lower() in st['qwords'])))
                rows.append(np.array([int(x) for x in feats], dtype=np.int64).reshape(1, -1))
                calls.append(('tool.halt', {'answer': w.id}))
        if not rows:
            return [], np.zeros((0, 1), dtype=np.int64)
        widest = max(r.shape[1] for r in rows)
        M = np.full((len(calls), widest), self.dim, dtype=np.int64)
        at = 0
        for r in rows:
            M[at:at + r.shape[0], :r.shape[1]] = r
            at += r.shape[0]
        return calls, M


class Policy:
    def __init__(self, featurizer=None, seed=0):
        self.f = featurizer or Featurizer()
        self.w = np.zeros(self.f.dim + 1)
        self.rng = np.random.default_rng(seed)

    def probabilities(self, M):
        s = self.w[M].sum(axis=1)
        s -= s.max()
        p = np.exp(s)
        return p / p.sum()

    def fit(self, examples, epochs=8, rate=0.3):
        """examples: [(M, index of the right call)]. Softmax regression over the candidates, by SGD."""
        for epoch in range(epochs):
            step = rate / (1 + 0.5 * epoch)
            for k in self.rng.permutation(len(examples)):
                M, gold = examples[k]
                p = self.probabilities(M)
                p[gold] -= 1.0
                np.add.at(self.w, M, -step * p[:, None])
                self.w[self.f.dim] = 0.0
        return self

    def choose(self, vm, abstain_below=0.0):
        calls, M = self.f.featurize(vm)
        if not calls:
            return None
        p = self.probabilities(M)
        best = int(p.argmax())
        if p[best] < abstain_below:
            return None
        name, params = calls[best]
        return vm.call(name, **params)

    def choices(self, vm):
        """(calls, probabilities) of the legal calls now: the interface the thinking loop uses."""
        calls, M = self.f.featurize(vm)
        return calls, (self.probabilities(M) if calls else [])

    def examples(self, vm, calls):
        """Replay calls; [(feature matrix, index of the call)], or None if a call is not offered."""
        out = []
        for name, params in calls:
            got, M = self.f.featurize(vm)
            if (name, params) not in got:
                return None
            out.append((M, got.index((name, params))))
            vm.step(vm.call(name, **params))
        return out

    def solve(self, vm, max_steps=10, abstain_below=0.0):
        return vm.run(lambda m: self.choose(m, abstain_below), max_steps)

    # ---- why: a call's score, fact by fact -----------------------------------------------------------------
    def explain(self, vm, name, params):
        """The score of one candidate call, as [(fact, feature index, weight)], in the order of its row. The
        weights add up to the score. Facts are named for the arithmetic TWires and tool.halt; for the others
        they are numbered."""
        calls, M = self.f.featurize(vm)
        row = M[calls.index((name, params))]
        labels = self._labels(vm, name, params, len(row))
        out = []
        for label, index in zip(labels, row.tolist()):
            if index != self.f.dim:
                out.append((label, index, float(self.w[index])))
        return out

    def _labels(self, vm, name, params, width):
        f = self.f
        st = f.static(vm)
        back = {v: k for k, v in f.vocab.items()}
        W, t = f.width, min(len(vm.trace), 6)
        q = [back.get(x, '?') for x in st['q'].tolist() if x > 0] or ['(none)']
        used_ids = {ref for c in vm.trace for _, ref in c.refs()}
        derived = [w.id for w in vm.numbers() if f.describe(vm, w, st)[4] == 2]
        latest = derived[-1] if derived else None
        kinds = {0: 'text', 1: 'KB', 2: 'computed'}

        def words(wire_id):
            d = f.describe(vm, vm.wmem[wire_id], st)
            return [back.get(x, '?') for x in d[0]] + [''] * (W - len(d[0])), d

        if name in f.ops or name in f.added:
            (wa, da), (wb, db) = words(params['a']), words(params['b'])
            va, vb = vm.value(params['a']), vm.value(params['b'])
            unit = lambda d: back.get(d[1], '-')                                             # noqa: E731
            verb = lambda d: back.get(d[2], '-')                                             # noqa: E731
            fits = lambda d: d[1] == st['qhead'] and d[1] != 0                               # noqa: E731
            order = {i: n for n, i in enumerate(x.id for x in vm.numbers())}
            labels = [f'{name}: the TWire itself', f'{name}: step {t}']
            labels += [f'{name}: a has {x}' if x else '' for x in wa] + [f'{name}: b has {x}' if x else '' for x in wb]
            labels += [f'{name}: question has {x}' for x in q]
            labels += [
                f'{name}: a and b count the same thing = {da[1] == db[1] and da[1] != 0}',
                f'{name}: a comes before b = {order[params["a"]] < order[params["b"]]}',
                f'{name}: a > b = {va > vb}',
                f'{name}: b divides a = {vb != 0 and abs(va % vb) < 1e-9}',
                f'{name}: a is {kinds[da[4]]}, b is {kinds[db[4]]}',
                f'{name}: already used: a {params["a"] in used_ids}, b {params["b"] in used_ids}',
                f'{name}: same sentence = {da[3] == db[3]}',
                f'{name}: counts what the question asks: a {fits(da)}, b {fits(db)}',
                f'{name}: verbs a {verb(da)}, b {verb(db)}',
                f'{name}: units a {unit(da)}, b {unit(db)}',
                f'{name}: sentences apart = {min(abs(da[3] - db[3]), 3)}',
                f'{name}: latest result: a {params["a"] == latest}, b {params["b"] == latest}',
            ]
            labels += [f'{name}: question has {x}, verb of a is {verb(da)}' for x in q]
            labels += [f'{name}: question has {x}, verb of b is {verb(db)}' for x in q]
        elif name == 'tool.halt' and vm.value(params['answer']) is not None:
            wa, da = words(params['answer'])
            idle = min(sum(1 for w in vm.numbers() if f.describe(vm, w, st)[4] == 0 and w.id not in used_ids
                           and f.describe(vm, w, st)[1] == st['qhead']), 3)
            labels = [f'{name}: the TWire itself', f'{name}: step {t}']
            labels += [f'{name}: answer has {x}' if x else '' for x in wa]
            labels += [f'{name}: question has {x}' for x in q]
            labels += [f'{name}: answer is {kinds[da[4]]}', f'{name}: answer already used = {params["answer"] in used_ids}',
                       f'{name}: answer counts what the question asks = {da[1] == st["qhead"] and da[1] != 0}',
                       f'{name}: answer is the latest result = {params["answer"] == latest}',
                       f'{name}: numbers of the text that count the asked thing and are not used yet = {idle}',
                       f'{name}: the same, with "latest result"']
        else:
            labels = []
        return labels + [f'{name}: fact {n + 1}' for n in range(len(labels), width)]

    # ---- the model file ------------------------------------------------------------------------------------
    def save(self, path):
        """One .npz file: the weights, and what is needed to compute the same feature numbers again: the
        vocabulary (a word's number is the order in which it was first seen) and the featurizer settings."""
        f = self.f
        settings = {'bits': int(np.log2(f.dim)), 'ops': f.ops, 'kb': f.kb, 'width': f.width, 'extra': f.extra,
                    'facts': f.facts, 'added': f.added}
        np.savez_compressed(path, weights=self.w, vocab=json.dumps(f.vocab), settings=json.dumps(settings))

    @classmethod
    def load(cls, path):
        data = np.load(path)
        settings = json.loads(str(data['settings']))
        f = Featurizer(settings['bits'], tuple(settings['ops']), settings['kb'], settings['width'],
                       tuple(settings['extra']), settings['facts'], tuple(settings.get('added', ())))
        f.vocab = json.loads(str(data['vocab']))
        policy = cls(f)
        policy.w = data['weights']
        return policy
