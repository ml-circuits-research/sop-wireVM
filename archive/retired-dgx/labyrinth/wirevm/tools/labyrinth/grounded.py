"""Finite, structured control experiment for DS38. No text interpretation.

The simulator alone sees World. A policy receives immutable State. Each field
initially has two candidate rows. A row with two distinct values is disputed.
A version change is disclosed only when verifying the corresponding read.
Local SOP calls are interpreted here, without changing the global TWire menu.
"""
from collections import Counter
from dataclasses import dataclass, replace
from functools import lru_cache

from ...sop import Wire, REF, STR, parse, serialize


@dataclass(frozen=True)
class Field:
    name: str
    rows: tuple[tuple[str, ...], tuple[str, ...]]
    revision: tuple[tuple[str, ...], tuple[str, ...]] | None = None


@dataclass(frozen=True)
class World:
    fields: tuple[Field, ...]
    goals: tuple[str, ...]
    choice: int | None  # hidden response of the simulated participant, None means refusal

    def __post_init__(self):
        if not isinstance(self.fields, tuple) or not isinstance(self.goals, tuple):
            raise ValueError("immutable field and goal tuples required")
        names = {f.name for f in self.fields}
        if any(not isinstance(n, str) or not n for n in names):
            raise ValueError("field names must be nonempty strings")
        if len(names) != len(self.fields) or not self.goals or not set(self.goals) <= names:
            raise ValueError("expected distinct fields and a nonempty subset of goals")
        if len(self.goals) != len(set(self.goals)) or self.choice not in (0, 1, None):
            raise ValueError("bad goals or simulated choice")
        for f in self.fields:
            for block in (f.rows, f.revision):
                if block is not None and (
                        not isinstance(block, tuple) or len(block) != 2 or
                        any(not isinstance(row, tuple) for row in block) or
                        any(not isinstance(v, str) or not v for row in block for v in row)):
                    raise ValueError("each snapshot needs two rows of nonempty strings")


@dataclass(frozen=True)
class Cell:
    status: str = "new"
    rows: tuple = ()  # (candidate id, tuple of source values)
    version: int = 0


@dataclass(frozen=True)
class State:
    names: tuple[str, ...]
    goals: tuple[int, ...]
    cells: tuple[Cell, ...]
    active: tuple[int, ...] = (0, 1)
    asked: bool = False
    stop: str = ""

    @property
    def blocked(self):
        return any(self.cells[i].status in ("missing", "conflict") or
                   self.cells[i].status == "ambiguous" and self.asked for i in self.goals)


def begin(world):
    names = tuple(f.name for f in world.fields)
    return State(names, tuple(names.index(g) for g in world.goals), tuple(Cell() for _ in names))


def menu(s):
    """Legality only. Distractors and premature interruptions are legal."""
    if s.stop:
        return ()
    actions = [("abstain", -1)]
    if not s.asked:
        actions.append(("ask", -1))
    if all(s.cells[i].status == "verified" for i in s.goals):
        actions.append(("answer", -1))
    ops = {"new": "read", "raw": "verify", "stale": "revise"}
    actions.extend((ops[c.status], i) for i, c in enumerate(s.cells) if c.status in ops)
    return tuple(actions)


def compare(rows, active):
    options = [set(values) for c, values in rows if c in active]
    if len(options) != len(active):
        raise ValueError("missing row in read result")
    if any(v != options[0] for v in options):
        return "ambiguous"
    if not options[0]:
        return "missing"
    return "verified" if len(options[0]) == 1 else "conflict"


def step(world, state, action):
    """The only effects are new immutable records on the chosen branch."""
    if action not in menu(state):
        raise ValueError("illegal call")
    op, i = action
    if op in ("answer", "abstain"):
        return replace(state, stop=op)
    if op == "ask":
        active = state.active if world.choice is None else (world.choice,)
        # Previously verified invariants survive narrowing. Recheck only mixed cells.
        cells = tuple(replace(c, status=compare(c.rows, active)) if c.status == "ambiguous" else c
                      for c in state.cells)
        return replace(state, asked=True, active=active, cells=cells)
    field, old = world.fields[i], state.cells[i]
    if op in ("read", "revise"):
        rows = field.rows if op == "read" else field.revision
        if rows is None:
            raise ValueError("missing revision")
        cell = Cell("raw", tuple((k, rows[k]) for k in state.active), int(op == "revise"))
    elif op == "verify":
        stale = field.revision is not None and not old.version
        cell = replace(old, status="stale" if stale else compare(old.rows, state.active))
    else:
        raise ValueError("unknown tool")
    return replace(state, cells=state.cells[:i] + (cell,) + state.cells[i+1:])


def answer(s):
    """Only verified values are released. No partial output on early termination."""
    if s.stop != "answer":
        return {}
    result = {}
    for i in s.goals:
        cell = s.cells[i]
        if cell.status != "verified" or compare(cell.rows, s.active) != "verified":
            raise ValueError("unverified value")
        result[s.names[i]] = dict(value=dict(cell.rows)[s.active[0]][0],
                                  version=cell.version, candidates=list(s.active))
    return result


def cost(act):
    return 4 if act[0] == "ask" else 1


def explore(world):
    """Offline teacher. Back up the exact cost of every legal branch of a finite DAG.

    Discharge every obligation or give a demonstrated blocker. An early refusal
    without evidence is unsuccessful even if the hidden world is unsolvable.
    """
    optimal = {}

    @lru_cache(None)
    def visit(s):
        if s.stop:
            return 0 if s.stop == "answer" or s.blocked else float("inf")
        q = {a: cost(a) + visit(step(world, s, a)) for a in menu(s)}
        best = min(q.values())
        optimal[s] = tuple(a for a, v in q.items() if v == best)
        return best

    distance = visit(begin(world))
    visit.cache_clear()
    return distance, optimal


def features(state, act, observed):
    """Operation and relative role, never names, values, hidden revisions or user choice."""
    op, i = act
    local = (op, i in state.goals)
    if not observed:
        return (local,)
    exposure = (state.asked, len(state.active))
    phases = tuple(sorted(set(state.cells[k].status for k in state.goals)))
    return ((exposure, phases, local), (exposure, local), local)


class Apprenticeship:
    """Tabulate the frequency of optimal actions among exposed candidates."""
    def __init__(self, observed=True):
        self.observed = observed
        self.votes = Counter()
        self.counts = Counter()
        self.states = 0
        self.worlds = 0

    def learn(self, world):
        _, labels = explore(world)
        self.worlds += 1
        self.states += len(labels)
        for state, best in labels.items():
            for a in menu(state):
                for k in features(state, a, self.observed):
                    self.counts[k] += 1
                    self.votes[k] += int(a in best)

    def score(self, s, act):
        for key in features(s, act, self.observed):
            if self.counts[key]:
                return self.votes[key] / self.counts[key]
        return 0.

    def __call__(self, s):
        # Same menu order for every control. Never query the private simulator.
        return max(menu(s), key=lambda a: self.score(s, a))


def _start(s):
    fields = [Wire(f"f{i}", "lab.field", [("name", STR, n)]) for i, n in enumerate(s.names)]
    return fields + [Wire("q", "lab.request", [("goal", REF, f"f{i}") for i in s.goals])]


def _call(s, a, n, sources):
    op, i = a
    refs = [("state", REF, f"s{n-1}" if n else "q")]
    if i >= 0:
        refs.append(("field", REF, f"f{i}"))
        if i in sources:
            refs.append(("source", REF, sources[i]))
    if op == "ask":
        refs.extend(("source", REF, sources[g]) for g, c in enumerate(s.cells)
                    if c.status == "ambiguous")
    if op == "answer":
        refs.extend(("proof", REF, sources[g]) for g in s.goals)
    return Wire(f"a{n}", f"tool.lab.{op}", refs)


def _apply(world, s, wire, n, sources):
    """Resolve the supplied SOP call against this branch's legal, grounded menu."""
    a = next((a for a in menu(s) if wire == _call(s, a, n, sources)), None)
    if a is None:
        raise ValueError("unknown call, bad reference or stale binding")
    nxt = step(world, s, a)
    facts = [("by", REF, wire.id)]
    if a[1] >= 0:
        cell = nxt.cells[a[1]]
        facts.extend([("status", STR, cell.status), ("version", STR, str(cell.version))])
        for candidate, row in cell.rows:
            facts.append(("candidate", STR, str(candidate)))
            facts.extend((f"value{candidate}", STR, value) for value in row)
    elif a[0] == "ask":
        facts.append(("choice", STR, str(nxt.active[0]) if len(nxt.active) == 1 else "refused"))
    elif a[0] == "answer":
        values = answer(nxt)
        for g in nxt.goals:
            facts.extend([("field", REF, f"f{g}"), ("value", STR, values[nxt.names[g]]["value"])])
    else:
        facts.append(("blocked", STR, str(nxt.blocked).lower()))
    result = Wire(f"s{n}", "lab.result", facts)
    for i, (old, new) in enumerate(zip(s.cells, nxt.cells)):
        if old != new:
            sources[i] = result.id
            if a[0] == "ask":
                facts.extend([("updated", REF, f"f{i}"), ("status", STR, new.status)])
    return nxt, result, a


def run(world, choose, budget=16):
    state, sources = begin(world), {}
    trace, moves = _start(state), []
    for n in range(budget):
        act = choose(state)
        if act not in menu(state):
            raise ValueError("invalid policy output")
        call = _call(state, act, n, sources)
        state, result, a = _apply(world, state, call, n, sources)
        trace.extend((call, result))
        moves.append(a)
        if state.stop:
            break
    return state, moves, serialize(trace)


def replay(world, sop):
    """Recompute results, never trust supplied observations. Also accepts budget-cut prefixes."""
    state, sources = begin(world), {}
    opening, wires = _start(state), parse(sop)
    if wires[:len(opening)] != opening or (len(wires) - len(opening)) % 2:
        raise ValueError("unexpected request or incomplete trace")
    for n, j in enumerate(range(len(opening), len(wires), 2)):
        state, result, _ = _apply(world, state, wires[j], n, sources)
        if result != wires[j+1]:
            raise ValueError("result does not replay")
    return state
