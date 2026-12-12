"""Thinking: when the first choice may be wrong, try variants, check them, decide, and keep what held.

    explore   a beam search over calls: at every step the few most likely calls are tried on forks of the
              machine; every fork that reaches tw.halt is a finished run
    check     each finished run is judged by checks that need no answer key (CHECKS; add your own)
    decide    the runs that pass vote for their answers with their probabilities; the answer with the most
              support wins; with too little support the system abstains
    consolidate  a decision with high support is turned into training examples: what was found by slow
              search becomes the model's first choice next time

The model alone (Policy.solve) is the fast path: one call per step, no way back. think() is the slow path.
"""
import math
from dataclasses import dataclass, field

from .search import same_answer
from .twires import TWIRES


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
            calls, M = policy.f.featurize(machine)
            if not calls:
                continue
            p = policy.probabilities(M)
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


# ---- checks: (vm) -> None when the run is plausible, else the reason it is not ----------------------------
def _unit(vm, wire_id, memo):
    """What a number counts, when that is known: the unit of a number of the text; for a sum or a difference
    of two numbers of one unit, that unit."""
    if wire_id in memo:
        return memo[wire_id]
    w = vm.wmem[wire_id]
    unit = w.get('unit')
    by = w.get('by')
    if unit is None and by:
        call = next(c for c in vm.trace if c.id == by)
        if call.type in ('tw.add', 'tw.sub'):
            a, b = _unit(vm, call.get('a'), memo), _unit(vm, call.get('b'), memo)
            unit = a if a and a == b else None
    memo[wire_id] = unit.lower() if unit else None
    return memo[wire_id]


def units_agree(vm):
    memo = {}
    for c in vm.trace:
        if c.type in ('tw.add', 'tw.sub'):
            a, b = _unit(vm, c.get('a'), memo), _unit(vm, c.get('b'), memo)
            if a and b and a != b:
                return f'{c.type} of {a} and {b}'
    return None


def _asked(vm):
    for w in vm.wmem.values():
        if w.type == 'syntax.nominal' and [d.lower() for d in w.all('dependent')][:2] == ['how', 'many']:
            return w
    return None


def count_is_whole(vm):
    if not isinstance(vm.answer, (int, float)) or _asked(vm) is None:
        return None
    if vm.answer < 0:
        return 'a negative count'
    if abs(vm.answer - round(vm.answer)) > 1e-9:
        return 'a count that is not whole'
    return None


def answer_unit_fits(vm):
    asked = _asked(vm)
    if asked is None or not isinstance(vm.answer, (int, float)):
        return None
    unit = _unit(vm, vm.answer_wire, {})
    if unit and unit != asked.get('head', '').lower():
        return f'the answer counts {unit}, the question asks for {asked.get("head")}'
    return None


def answer_is_computed_or_found(vm):
    """A number of the text given back as it stands answers nothing."""
    if isinstance(vm.answer, (int, float)) and vm.origin.get(vm.answer_wire) == 'problem':
        return 'the answer is a number of the text'
    return None


def lookups_used(vm):
    used = {ref for c in vm.trace for _, ref in c.refs()}
    for c in vm.trace:
        if TWIRES[c.type].tier >= 1 and not TWIRES[c.type].pure and c.type != 'tw.halt':
            brought = [i for i, via in vm.origin.items() if via == c.id]
            if brought and not any(i in used for i in brought):
                return f'{c.type} brought nothing that was used'
    return None


def fact_fits_question(vm):
    if isinstance(vm.answer, (int, float)) or vm.answer_wire is None or not vm.is_fact(vm.answer_wire):
        return None
    question = next((c for c in reversed(list(vm.wmem.values()))
                     if c.type == 'syntax.clause' and c.get('form') == 'interrogative'), None)
    if question is None:
        return None
    words = set()

    def collect(i, seen):
        if i in seen or i not in vm.wmem:
            return
        seen.add(i)
        w = vm.wmem[i]
        words.update(v.lower() for _, v in w.strings())
        for _, ref in w.refs():
            collect(ref, seen)
    seen = set()
    collect(question.id, seen)
    for w in vm.wmem.values():                              # relations that start inside the question
        if w.type == 'syntax.relation' and w.get('from') in seen:
            collect(w.id, seen)
    fact = vm.wmem[vm.answer_wire]
    if fact.type.rsplit('.', 1)[-1].lower() not in words:
        return 'the fact is not of the kind the question asks for'
    values = [str(v).lower() for _, _, v in fact.slots]
    if not any(v in words for v in values):
        return 'the fact is not about what the question names'
    if all(v in words for v in values):
        return 'the fact only repeats the question'
    return None


CHECKS = [units_agree, count_is_whole, answer_unit_fits, answer_is_computed_or_found, lookups_used, fact_fits_question]


# ---- what is in force: a wire of the session that every answer must respect ------------------------------
def _bound(vm, wire):
    """`@c1 vm.bound unit="pencils" maximum=100`: an answer that counts that unit stays within the bounds."""
    if not isinstance(vm.answer, (int, float)):
        return None
    asked = _asked(vm)
    unit = wire.get('unit')
    if unit and asked is not None and asked.get('head', '').lower() != unit.lower():
        return None
    low, high = wire.get('minimum'), wire.get('maximum')
    if high is not None and vm.answer > float(high):
        return f'above the limit of {high} in force'
    if low is not None and vm.answer < float(low):
        return f'below the limit of {low} in force'
    return None


IN_FORCE = {'vm.bound': _bound}            # wire type -> (vm, wire) -> reason or None; add your own


def in_force_checks(vm):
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


def consolidate(decision, make_vm, featurizer):
    """The winning run as training examples [(feature matrix, index of the call)], replayed on a fresh
    machine. Returns [] when the decision abstained or a call is not among the candidates."""
    if decision.answer is None or decision.run is None:
        return []
    vm, out = make_vm(), []
    for name, params in decision.run.calls():
        calls, M = featurizer.featurize(vm)
        if (name, params) not in calls:
            return []
        out.append((M, calls.index((name, params))))
        vm.step(vm.call(name, **params))
    return out
