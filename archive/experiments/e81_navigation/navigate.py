"""Search the unmodified E48 machine on forks, separated from any answer key."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256

import numpy as np

from wirevm import Refused
from wirevm.sop import REF
from wirevm.tools import toolvss

ARMS = ('direct', 'complete', 'vsa', 'local', 'supplied')
DIM = 1024


def effect(vm):
    """Read what actually completed, irrespective of which tool delivered it."""
    if not vm.halted:
        raise ValueError('a partial branch has no terminal effect')
    ready, = (w for w in vm.wmem.values() if w.type == 'dialog.ready')
    return ready.get('group'), any(w.type == 'dialog.record' for w in vm.wmem.values())


@lru_cache(maxsize=32768)
def coordinate(parts):
    h = int.from_bytes(sha256(repr(parts).encode()).digest()[:8], 'big')
    return h % DIM, 1 if (h // DIM) % 2 else -1


def local(vm):
    y = np.zeros(DIM)

    def add(*feature):
        idx, sign = coordinate(feature)
        y[idx] += sign

    for w in vm.wmem.values():
        origin = vm.origin[w.id]
        add(origin, w.type)
        for key, kind, value in w.slots:
            add(origin, w.type, key, kind)
            label = vm.wmem[value].type if kind == REF and value in vm.wmem else value.casefold()
            add(origin, w.type, key, kind, label)
    return y / np.linalg.norm(y)


def features(model, vm):
    if vm.trace:
        raise ValueError('projection accepts only initial states')
    state = model.initial_state(vm).astype(np.float64)
    return state / np.linalg.norm(state), local(vm)


class Projection:
    def __init__(self, inputs, effects):
        self.classes = sorted(set(effects))
        y = np.eye(len(self.classes))[[self.classes.index(e) for e in effects]]
        self.maps = []
        for rows in zip(*inputs):
            x = np.stack(rows)
            if x.shape != (len(effects), DIM):
                raise ValueError('unexpected representation size')
            self.maps.append(np.linalg.solve(x.T @ x + np.eye(DIM), x.T @ y))

    def preferences(self, inputs):
        return [dict(zip(self.classes, x @ matrix, strict=True))
                for x, matrix in zip(inputs, self.maps, strict=True)]


@dataclass
class Path:
    vm: object
    prob: float
    greedy: bool


def explore(model, root, blocked=(), depth=8):
    """Exhaust all legal moves. No branch mutates any live dialogue."""
    if root.trace or root.halted or model.plan:
        raise ValueError('expected a fresh turn and an observation-dependent policy')
    complete = []
    count = Counter()

    def visit(vm, mass, direct):
        if vm.halted:
            complete.append(Path(vm, mass, direct))
            return
        if len(vm.trace) == depth:
            count['truncated'] += 1
            return
        actions = vm.candidates(model.menu_names())
        if len(actions) > 1:
            actual, probabilities = model.choices(vm)
            assert actual == actions
        else:
            probabilities = np.ones(len(actions))
        moves = [(action, float(p)) for action, p in zip(actions, probabilities, strict=True)
                 if action[0] not in blocked]
        if not moves:
            return
        total = sum(p for _, p in moves)
        if not total:
            raise ValueError('available probabilities underflowed')
        best = max(range(len(moves)), key=lambda i: moves[i][1])
        for i, ((name, args), p) in enumerate(moves):
            branch = vm.fork()
            count['calls'] += 1
            try:
                branch.step(branch.call(name, **args))
            except Refused:
                count['refused'] += 1
                continue
            visit(branch, mass * (p / total), direct and i == best)

    visit(root, 1., True)
    complete.sort(key=lambda route: -route.prob)
    count['terminals'] = len(complete)
    return complete, count


def select(paths, preferences, supplied):
    """The only use of the supplied effect is in the final diagnostic."""
    best = {}
    direct = None
    for path in paths:  # stable highest-probability first
        best.setdefault(effect(path.vm), path.vm)
        if path.greedy:
            assert direct is None
            direct = path.vm
    # If every reachable effect is unseen, back off to the best complete path.
    learned = [best[max(best, key=lambda e: rank.get(e, -np.inf))] if best else None
               for rank in preferences]
    return [direct, paths[0].vm if paths else None, *learned, best.get(supplied)]


def begin(bot, sop, index=0, history=None, previous=(), entries=None):
    return toolvss.begin(bot.kb, sop, index, history, entries, previous, machine=bot.machine)


def cache_levels(model):
    model.enc.level = lru_cache(maxsize=512)(model.enc.level)
