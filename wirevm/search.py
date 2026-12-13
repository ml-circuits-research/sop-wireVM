"""Trace discovery: from a problem and what is known of its solution to a sequence of TWire calls.

The search is never blind (docs/specs/DS/DS03-self-learning.md):

  typed       only wires that carry a number are arguments of a computing TWire; the registry says which
              TWires compute
  bottom-up   expressions are built by size, and two expressions that are the same function of the problem's
              numbers are kept once (their fingerprint in the field Z_P is equal)
  meet        the last operation is not enumerated: for a left operand the right one is solved for and looked
              up by value
  bounded     the knowledge base enters as a few leaves, the numbers a tolerant lookup returns for the
              problem's own nominals, each at the cost of one tool.kb-find step

A found expression is then filtered by what the solution gives (select()): the answer only, the answer of a
twin problem, the intermediate values, or the steps themselves.
"""
import math

from .twires import P, TWIRES


def const_fp(v):
    for k in range(0, 7):
        scaled = v * 10 ** k
        if abs(scaled - round(scaled)) < 1e-9:
            return int(round(scaled)) % P * pow(10 ** k % P, P - 2, P) % P
    return None


def close(a, b):
    return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))


def same_answer(got, expected):
    """Answers are numbers, or text (a head word, a fact)."""
    if got is None or expected is None:
        return False
    if isinstance(got, (int, float)) and isinstance(expected, (int, float)):
        return close(got, expected)
    return str(got) == str(expected)


def find_calls(vm, expected, names, max_depth=2, from_question=True):
    """Discovery for TWires that do not compute a number (an engine, a lookup): breadth-first over their
    calls, each on a nominal of the problem, until some wire of working memory is the expected answer.
    Returns [(twire name, {param: wire id})] ending in tool.halt, or None. The search is small because a call
    that brings nothing is dropped and every call is bounded; the answer is checked exactly. Nominals are
    tried from the last one back (from_question), so that among equal traces the one that starts from the
    question is found first: the same arrangement for every problem of a kind."""
    frontier = [(vm, [])]
    for depth in range(max_depth + 1):
        grown = []
        for machine, calls in frontier:
            for w in machine.numbers() + machine.facts():
                if same_answer(machine.read_answer(w.id), expected):
                    return calls + [('tool.halt', {'answer': w.id})]
            if depth == max_depth:
                continue
            for name in names:
                key = TWIRES[name].params[0][0]
                asked = {c.get(key) for c in machine.trace if c.type == name}
                wires = list(machine.wmem.values())
                for w in (reversed(wires) if from_question else wires):
                    if w.id in asked or not TWIRES[name].accepts(machine, TWIRES[name].params[0][1], w.id):
                        continue
                    fork = machine.fork()
                    try:
                        made = fork.step(fork.call(name, **{key: w.id}))
                    except Exception:
                        continue
                    if made:
                        grown.append((fork, calls + [(name, {key: w.id})]))
        frontier = grown
    return None


def leaves_of(vm, rng):
    """The numbers a trace may start from: [(wire id, value, fingerprint, about)]. A number of the problem
    is a variable (a random fingerprint); a number of the knowledge base is a constant. `about` is the
    nominal whose lookup brings a KB number, None for a number already in working memory."""
    out, have = [], set()
    for w in vm.numbers():
        fp = const_fp(vm.value(w.id)) if w.id.startswith('k.') else rng.randrange(2, P)
        out.append((w.id, vm.value(w.id), fp, None))
        have.add(w.id)
    if vm.kb is not None:
        lookup = TWIRES['tool.kb-find']
        for w in list(vm.wmem.values()):
            if not lookup.accepts(vm, lookup.params[0][1], w.id):      # the wires a lookup may be asked about
                continue
            for found in vm.kb.find(vm.words_of(w.id), vm.k):
                try:
                    value = float(found.get('value'))
                except (TypeError, ValueError):
                    continue
                if found.id not in have:
                    have.add(found.id)
                    out.append((found.id, value, const_fp(value), w.id))
    return out


def computing(names=None):
    return [t for t in TWIRES.values() if t.pure and (names is None or t.name in names)]


def discover(leaves, target, max_ops=3, ops=None):
    """Every functionally distinct expression of at most max_ops operations whose value is the target.
    Returns [(cost, fingerprint, expression)]; cost = operations + KB lookups. An expression is
    ('leaf', i) or (twire name, left, right)."""
    ops = ops or computing()
    level0, seen = [], set()
    for i, (_, v, fp, _) in enumerate(leaves):
        if fp not in seen:
            seen.add(fp)
            level0.append((v, fp, ('leaf', i)))
    levels, hits = [level0], []

    def lookups(expr):
        if expr[0] == 'leaf':
            return {expr[1]} if leaves[expr[1]][3] else set()
        return lookups(expr[1]) | lookups(expr[2])

    def emit(s, op, a, b, keep):
        v = op.pure(a[0], b[0])
        if v is None or not math.isfinite(v) or abs(v) > 1e12:
            return
        hit = close(v, target)
        if not keep and not hit:
            return
        f = op.fp(a[1], b[1])
        if f is None or f in seen:
            return
        seen.add(f)
        entry = (v, f, (op.name, a[2], b[2]))
        if keep:
            levels[s].append(entry)
        if hit:
            hits.append((s + len(lookups(entry[2])), f, entry[2]))

    for s in range(1, max_ops + 1):
        last = s == max_ops
        levels.append([])
        for i in range(s):
            j = s - 1 - i
            A, B = levels[i], levels[j]
            if last and all(op.solve for op in ops):
                index = {}
                for b in B:
                    index.setdefault(round(b[0], 6), []).append(b)
                for a in A:
                    for op in ops:
                        need = op.solve(a[0], target)
                        if need is None or not math.isfinite(need):
                            continue
                        for b in index.get(round(need, 6), ()):
                            if a is b and not op.commutative:
                                continue
                            emit(s, op, a, b, False)
                continue
            for ia, a in enumerate(A):
                for ib, b in enumerate(B):
                    for op in ops:
                        if op.commutative and not (i < j or (i == j and ia <= ib)):
                            continue
                        if i == j and ia == ib and not op.commutative:
                            continue
                        emit(s, op, a, b, not last)
    return sorted(hits, key=lambda h: h[0])


def evaluate(expr, values):
    if expr[0] == 'leaf':
        return values[expr[1]]
    a, b = evaluate(expr[1], values), evaluate(expr[2], values)
    return None if a is None or b is None else TWIRES[expr[0]].pure(a, b)


def fits(expr, twins):
    """Does the expression give every twin problem's answer on that twin's numbers? twins: [(values, answer)]"""
    for values, answer in twins:
        v = evaluate(expr, values)
        if v is None or not close(v, answer):
            return False
    return True


def select(hits, leaves, how, rng, twins=()):
    """Choose one expression among the hits of discover().

      answer   the cheapest; ties at random
      twin     the cheapest among those that also give each twin problem's answer on the twin's numbers:
               a shortcut that fits one instance by chance seldom fits another
    """
    pool = hits
    if how == 'twin':
        pool = [h for h in hits if fits(h[2], twins)]
    if not pool:
        return None
    best = pool[0][0]
    return rng.choice([h for h in pool if h[0] == best])


def substitute(expr, pool):
    if expr[0] == 'leaf':
        return pool[expr[1]]
    return (expr[0], substitute(expr[1], pool), substitute(expr[2], pool))


def by_waypoints(leaves, waypoints, rng, ops=None, max_ops=2):
    """The solution gives its intermediate values, in order, the answer last. Each value is reached from
    the leaves and the values reached before it; the cheapest way, ties at random. Returns the expression
    of the answer over the leaves, or None."""
    pool = list(leaves)                                   # grows by one entry per waypoint
    exprs = [('leaf', i) for i in range(len(leaves))]
    for n, target in enumerate(waypoints):
        hits = discover(pool, target, 1, ops) or discover(pool, target, max_ops, ops)
        if not hits:
            return None
        best = hits[0][0]
        _, fp, expr = rng.choice([h for h in hits if h[0] == best])
        exprs.append(substitute(expr, exprs))
        pool.append((f'waypoint{n}', target, fp, None))
    return exprs[-1]


def by_steps(leaves, steps, rng, twins=(), limit=64):
    """The solution gives its steps: (twire name, left value, right value), in order. Only which wire holds
    an operand value is open. Among wires of equal value one is taken at random; with twins, the readings that
    also give every twin problem's answer come first. Returns the expression of the
    last step over the leaves, or None when a value is held by no wire."""
    readings = [([(v, ('leaf', i)) for i, (_, v, _, _) in enumerate(leaves)], None)]
    for name, a, b in steps:
        grown = []
        for nodes, _ in readings:
            left = [e for v, e in nodes if close(v, a)]
            right = [e for v, e in nodes if close(v, b)]
            for x in left:
                for y in right:
                    expr = (name, x, y)
                    grown.append((nodes + [(TWIRES[name].pure(a, b), expr)], expr))
        if not grown:
            return None
        readings = grown if len(grown) <= limit else rng.sample(grown, limit)
    exprs = [e for _, e in readings]
    if twins:
        exprs = [e for e in exprs if fits(e, twins)] or exprs
    return rng.choice(exprs)


def ordered_steps(expr, values, out=None):
    """A reference expression as the steps of a worked solution: [(twire name, left value, right value)]."""
    out = [] if out is None else out
    if expr[0] != 'leaf':
        ordered_steps(expr[1], values, out)
        ordered_steps(expr[2], values, out)
        out.append((expr[0], evaluate(expr[1], values), evaluate(expr[2], values)))
    return out


def compile_trace(expr, leaves, order):
    """An expression as TWire calls in a fixed order. Returns [(twire name, {param: node})], where a node
    is a leaf's wire id or ('result', n) for the n-th computed value. order: wire id -> position in working
    memory; it fixes the operand order of commutative TWires and which operand is computed first."""
    calls, brought, n = [], set(), [0]

    def first_leaf(e):
        return order.get(leaves[e[1]][0], 10 ** 6 + e[1]) if e[0] == 'leaf' else min(first_leaf(e[1]), first_leaf(e[2]))

    def walk(e):
        if e[0] == 'leaf':
            wire, _, _, about = leaves[e[1]]
            if about and wire not in brought:
                brought.add(wire)
                calls.append(('tool.kb-find', {'about': about}))
            return wire
        sides = [e[1], e[2]]
        if first_leaf(sides[1]) < first_leaf(sides[0]):          # compute the earlier operand first
            nodes = [None, walk(sides[1])]
            nodes[0] = walk(sides[0])
        else:
            nodes = [walk(sides[0]), walk(sides[1])]
        n[0] += 1
        calls.append((e[0], {'a': nodes[0], 'b': nodes[1]}))
        return ('result', n[0])
    top = walk(expr)
    calls.append(('tool.halt', {'answer': top}))
    return calls


def replay(vm, calls, on_step=None):
    """Execute compiled calls on a machine. on_step(vm, twire name, params) is called before each step with
    the parameters bound to wire ids; the operands of a commutative TWire are put in working-memory order."""
    results = {}
    for name, params in calls:
        bound = {k: (results[v[1]] if isinstance(v, tuple) else v) for k, v in params.items()}
        if TWIRES[name].commutative and TWIRES[name].pure:
            position = {i: n for n, i in enumerate(vm.wmem)}
            a, b = sorted((bound['a'], bound['b']), key=lambda i: position[i])
            bound = {'a': a, 'b': b}
        if on_step:
            on_step(vm, name, bound)
        made = vm.step(vm.call(name, **bound))
        if TWIRES[name].pure:
            results[len(results) + 1] = made[0]
    return vm


def gold_expression(program, leaves, wire_of_kb):
    """A reference program of the toy world (wirevm/toy.py) as an expression over the leaves."""
    index = {wire: i for i, (wire, _, _, _) in enumerate(leaves)}
    q = [i for i, (wire, _, _, about) in enumerate(leaves) if wire.startswith('q')]
    names = {'+': 'tool.add', '-': 'tool.sub', '*': 'tool.mul', '/': 'tool.div'}

    def walk(p):
        if p[0] == 'q':
            return ('leaf', q[p[1]])
        if p[0] == 'k':
            return ('leaf', index[wire_of_kb[p[1]]])
        return (names[p[0]], walk(p[1]), walk(p[2]))
    return walk(program)


def fingerprint(expr, leaves):
    if expr[0] == 'leaf':
        return leaves[expr[1]][2]
    return TWIRES[expr[0]].fp(fingerprint(expr[1], leaves), fingerprint(expr[2], leaves))
