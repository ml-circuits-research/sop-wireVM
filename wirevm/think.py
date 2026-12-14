"""Thinking: when the first choice may be wrong, try variants, check them, decide, and keep what held.

    explore   a beam search over calls: at every step the few most likely calls are tried on forks of the
              machine; every fork that reaches tool.halt is a finished run
    check     each finished run is judged by the checks registered as tools (register_check). None is
              registered by default: no hand-written rule judges a run; only the constraints said in the
              session and kept in force (vm.bound) are applied
    decide    the runs that pass vote for their answers with their probabilities; the answer with the most
              support wins; with too little support the system abstains
    consolidate  a decision with high support is turned into training examples: what was found by slow
              search becomes the model's first choice next time

The model alone (Model.solve) is the fast path: one call per step, no way back. think() is the slow path:
the architecture called Search (docs/specs/DS/DS32-three-architectures.md).
"""
import math
from dataclasses import dataclass, field

from .search import same_answer
from .twires import CHECKS, IN_FORCE


@dataclass
class Run:
    vm: object
    logp: float
    reasons: list = field(default_factory=list)

    @property
    def answer(self):
        return self.vm.answer

    def calls(self):
        return [(c.type, {k: v for k, v in c.refs()}) for c in self.vm.trace]


@dataclass
class Decision:
    answer: object            # None = abstained
    support: float            # share of the probability of all finished runs that passed and gave this answer
    run: Run = None
    runs: list = field(default_factory=list)


def explore(policy, vm, beam=6, branch=3, max_steps=8, floor=0.01):
    """Finished runs, most likely first."""
    live, done = [(vm.fork(), 0.0)], []
    for _ in range(max_steps):
        grown = []
        for machine, logp in live:
            calls, p = policy.choices(machine)
            if not len(calls):
                continue
            for i in p.argsort()[::-1][:branch]:
                if p[i] < floor:
                    break
                fork = machine.fork()
                name, params = calls[int(i)]
                try:
                    fork.step(fork.call(name, **params))
                except Exception:
                    continue
                (done if fork.halted else grown).append((fork, logp + math.log(p[i])))
        live = sorted(grown, key=lambda s: -s[1])[:beam]
        if not live:
            break
    return [Run(m, lp) for m, lp in sorted(done, key=lambda s: -s[1])]


def in_force_checks(vm):
    """The checks that the session's wires in force put on this run (register_in_force)."""
    out = []
    for w in vm.wmem.values():
        fn = IN_FORCE.get(w.type)
        if fn and vm.origin.get(w.id) == 'context':
            out.append(lambda m, w=w, fn=fn: fn(m, w))
    return out


def decide(runs, checks=None, min_support=0.0):
    """Vote among the runs that pass every check. support = probability of the passing runs that give the
    winning answer / probability of all finished runs."""
    checks = CHECKS if checks is None else checks
    total = sum(math.exp(r.logp) for r in runs)
    if not runs or total <= 0:
        return Decision(None, 0.0, None, runs)
    groups = []                                             # [answer, weight, best run]
    for r in runs:
        r.reasons = [why for why in (check(r.vm) for check in checks + in_force_checks(r.vm)) if why]
        if r.reasons:
            continue
        for g in groups:
            if same_answer(g[0], r.answer):
                g[1] += math.exp(r.logp)
                break
        else:
            groups.append([r.answer, math.exp(r.logp), r])
    if not groups:
        return Decision(None, 0.0, None, runs)
    answer, weight, run = max(groups, key=lambda g: g[1])
    support = weight / total
    return Decision(answer if support >= min_support else None, support, run, runs)


def think(policy, vm, beam=6, branch=3, max_steps=8, checks=None, min_support=0.0):
    return decide(explore(policy, vm, beam, branch, max_steps), checks, min_support)


def consolidate(decision, make_vm, model):
    """The winning run as training examples, replayed on a fresh machine (model.examples). Returns [] when the
    decision abstained or a call is not among the legal calls."""
    if decision.answer is None or decision.run is None:
        return []
    return model.examples(make_vm(), decision.run.calls()) or []
