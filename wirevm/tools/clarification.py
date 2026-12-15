"""Conditional navigation over a single public result. Choices are host events."""
from collections import defaultdict
from copy import copy
from dataclasses import dataclass
from functools import lru_cache
from secrets import token_hex

from .destinations import compatible, resolve


@dataclass(frozen=True)
class Path:
    field: str = ''
    branches: tuple = ()
    depth: int = 0
    total: int = 0

    def leaves(self):
        if not self.field:
            yield ()
        for option, child in self.branches:
            for rest in child.leaves():
                yield ((self.field, option), *rest)


def path(axes, candidates, goals, public=(), budget=2):
    """Shortest worst-case decision tree over the requested projection of the rows."""
    if budget not in (0, 1, 2):
        raise ValueError('expected a budget of zero, one or two choices')
    if not candidates or not goals or len(set(goals)) != len(goals) or not set(goals) <= set(axes):
        return None
    if any(not row.get(k) for row in candidates for k in goals):
        return None  # A truthful choice could lead to an incomplete record.
    allowed = sorted((set(public) & set(axes)) - set(goals))

    @lru_cache(None)
    def best(ids, remaining):
        if len(resolve([candidates[i] for i in ids], goals)) == len(goals):
            return Path()
        if not remaining:
            return None
        choices = []
        for field in allowed:
            groups = defaultdict(list)
            for i in ids:
                value = candidates[i].get(field)
                if not isinstance(value, str) or not value:
                    break
                groups[value].append(i)
            else:
                if not 2 <= len(groups) <= 8:
                    continue
                branches = tuple((v, best(tuple(group), remaining-1))
                                 for v, group in sorted(groups.items()))
                if all(child for _, child in branches):
                    choices.append(Path(field, branches, 1+max(c.depth for _, c in branches),
                                        len(ids)+sum(c.total for _, c in branches)))
        return min(choices, key=lambda p: (p.depth, p.total, len(p.branches), p.field), default=None)

    return best(tuple(range(len(candidates))), budget)


def narrow(facts, steps):
    """Intersect an earlier disjunction with a choice from a surviving row."""
    chosen = dict(steps)
    if len(chosen) != len(steps):
        raise ValueError('repeated split')
    for k, value in steps:
        choices = {v for field, vs in facts if field == k for v in vs}
        if choices and value not in choices:
            raise ValueError('choice contradicts evidence')
    return [(k, vs) for k, vs in facts if k not in chosen] + [(k, (v,)) for k, v in steps]


def abstain(reason):
    return dict(status='abstained', reason=reason, grounded=False)


class Clarification:
    """One request at a time. Never interpret a menu selection as a free-form reply."""
    def __init__(self, session, *, public=(), budget=2):
        self.session = session
        self.public = frozenset(public)
        self.budget = budget
        self.pending = None

    def cancel(self):
        self.pending = None

    def _key(self):
        s = self.session
        return (id(s.index), tuple(s.index.axes), s.attachment, s.source, s.digest(),
                s.bot.index, id(s.bot.history), self.public)

    def _branch(self, steps):
        s = copy(self.session)
        s.attach(s.records, narrow(s.facts, steps))
        return s

    def ask(self, text):
        s = self.session
        sop, = s.bot.reader.read([text])
        goals = s.index.project(sop, s.facts, s.vocabulary, s.model) if sop else ()
        return self.start(sop, goals)

    def start(self, sop, goals):
        if self.pending:
            raise ValueError('finish or cancel the pending choice')
        s = self.session
        s.calls = []
        s.proposed = goals = tuple(goals)
        if not sop or not goals:
            return abstain('no_read')
        if s.source != s.digest():
            return abstain('stale')
        candidates = compatible(s.records, s.facts, s.index.axes)
        tree = path(s.index.axes, candidates, goals, self.public, self.budget)
        if tree is None:
            return abstain('unavailable')
        if tree.depth:
            # Rehearse each possible complete answer on an isolated attachment.
            for steps in tree.leaves():
                result, reason = self._branch(steps).execute(sop, goals)
                if not result:
                    return abstain('branch_'+reason)
        return self._walk(sop, goals, tree, ())

    def _walk(self, sop, goals, tree, steps):
        s = self.session
        if tree.depth:
            token = token_hex(16)
            self.pending = token, self._key(), sop, goals, tree, steps
            return dict(status='clarify', grounded=False, field=tree.field,
                        options=tuple(v for v, _ in tree.branches), token=token)
        branch = self._branch(steps) if steps else s
        result, reason = branch.execute(sop, goals, commit=True)
        if not result:
            return abstain(reason)
        if steps:
            prior = s.source
            s.attach(s.records, branch.facts)
            s.calls = branch.calls
            result.update(previous_source=prior, choices=steps)
            s.bot.explanation.update(previous_source=prior, choices=steps)
        return result

    def choose(self, token, value):
        if self.pending is None or token != self.pending[0]:
            return abstain('expired')
        _, saved, sop, goals, tree, steps = self.pending
        if saved != self._key():
            self.cancel()
            return abstain('stale')
        child = dict(tree.branches).get(value)
        if child is None:
            return abstain('unknown_choice')
        self.cancel()
        return self._walk(sop, goals, child, (*steps, (tree.field, value)))
