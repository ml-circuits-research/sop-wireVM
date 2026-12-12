"""The machine: three memories and one loop.

  KB    long-term memory: very large, read only through bounded, tolerant lookups (kb.py)
  CTXT  context memory: facts kept between problems of one session. The run time writes it, not the model:
        when a run halts, the answer and the wires it was derived from are promoted into CTXT.
  WMem  working memory: the wires of the problem (from soplang-nlu), what TWires bring from KB and CTXT, and
        what TWires derive. It only grows during a problem; every wire keeps where it came from.

A step executes one TWire call, itself a wire: `@t3 tw.mul a=$q1 b=$q2`. Its parameters are references to
wires of WMem. The call may add wires to WMem; it is appended to the trace. The run ends with tw.halt, at the
step limit, or when the chooser abstains. Problem wires, trace and derived wires together are one circuit.
"""
import re

from .sop import ATOM, REF, STR, Wire, parse

NUMBER = re.compile(r'^\$?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)%?$')
ORDINAL = re.compile(r'^(\d+)(?:st|nd|rd|th)$', re.I)
CLOCK = re.compile(r'^(\d{1,2}):(\d{2})$')
WITH_UNIT = re.compile(r'^(\d+(?:\.\d+)?)([A-Za-z]+)$')


class Refused(Exception):
    """A call the machine does not execute: an unknown TWire, a parameter of the wrong kind, no room."""


def number_of(word):
    m = NUMBER.match(word)
    return float(m.group(1).replace(',', '')) if m else None


def quantities(words):
    """The numbers among the words of one nominal, in order: [(value, form, unit)]. soplang-nlu's words are
    the text's own: "20,000" arrives as "20" and "000", "22kg" and "3rd" and "10:45" as one word each.
      20 000     -> 20000          (a word of three digits after a number of one to three digits)
      22kg       -> 22, unit "kg"
      3rd        -> 3, form ordinal
      10:45      -> 10.75, form time (hours)
    """
    out, i = [], 0
    while i < len(words):
        word = words[i]
        value = number_of(word)
        if value is not None:
            if re.fullmatch(r'\d{1,3}', word):
                while i + 1 < len(words) and re.fullmatch(r'\d{3}', words[i + 1]):
                    i += 1
                    value = value * 1000 + float(words[i])
            out.append((value, None, None))
        elif ORDINAL.match(word):
            out.append((float(ORDINAL.match(word).group(1)), 'ordinal', None))
        elif CLOCK.match(word):
            h, m = CLOCK.match(word).groups()
            out.append((float(h) + float(m) / 60.0, 'time', None))
        elif WITH_UNIT.match(word):
            v, unit = WITH_UNIT.match(word).groups()
            out.append((float(v), None, unit))
        i += 1
    return out


def fmt(value):
    if abs(value - round(value)) < 1e-9 and abs(value) < 1e15:
        return str(int(round(value)))
    return repr(round(value, 9))


class VM:
    IN_FORCE = ('semantic-goal.constraint', 'semantic-goal.preference', 'vm.bound')

    def __init__(self, kb=None, k=4, capacity=512, ctxt=None, name='p1', in_force=None):
        self.kb, self.k, self.capacity, self.name = kb, k, capacity, name
        self.in_force = self.IN_FORCE if in_force is None else tuple(in_force)
        self.ctxt = ctxt if ctxt is not None else {}    # id -> Wire; shared by the problems of a session
        self.wmem = {}          # id -> Wire, in the order they came
        self.origin = {}        # wire id -> 'problem', or the id of the call that brought or made it
        self.trace = []         # the executed calls
        self.halted, self.answer, self.answer_wire = False, None, None
        self.proof = {}         # wire id -> how an engine derived it: {'via': rule, 'from': [premises]}
        self._n = {'q': 0, 'r': 0, 't': 0, 'd': 0}

    # ---- memories ---------------------------------------------------------------------------------
    def new_id(self, prefix):
        self._n[prefix] += 1
        return f'{prefix}{self._n[prefix]}'

    def room(self):
        return self.capacity - len(self.wmem)

    def into_wmem(self, wire, origin):
        if wire.id in self.wmem:
            return False
        if self.room() <= 0:
            raise Refused('working memory is full')
        self.wmem[wire.id] = wire
        self.origin[wire.id] = origin
        return True

    def load(self, sop):
        """Put the circuit of a problem into WMem. Every number word of a nominal also becomes a vm.num
        wire, `@q1 vm.num value=48 of=$w3 unit="clips"` (quantities()). This is perception, not a decision
        of the model."""
        wires = parse(sop) if isinstance(sop, str) else list(sop)
        for w in wires:
            self.into_wmem(w, 'problem')
        for c in list(self.ctxt.values()):               # what is in force in this session comes by itself
            if c.type in self.in_force:
                for w in self.statement(c.id):
                    self.into_wmem(w, 'context')
        for w in wires:
            if w.type != 'syntax.nominal':
                continue
            head = w.get('head', '')
            head_unit = head if not quantities([head]) else None
            for value, form, unit in quantities([word for _, word in w.strings()]):
                slots = [('value', ATOM, fmt(value)), ('of', REF, w.id)]
                if unit or head_unit:
                    slots.append(('unit', STR, unit or head_unit))
                if form:
                    slots.append(('form', ATOM, form))
                self.into_wmem(Wire(self.new_id('q'), 'vm.num', slots), 'problem')
        return wires

    def value(self, wire_id):
        """The number a wire carries under `value`, or None."""
        w = self.wmem.get(wire_id)
        if w is None:
            return None
        try:
            return float(w.get('value'))
        except (TypeError, ValueError):
            return None

    def is_fact(self, wire_id):
        """A wire that states something and carries no number: a KB wire or one an engine derived."""
        w = self.wmem[wire_id]
        return not w.type.startswith(('syntax.', 'vm.', 'tw.')) and self.value(wire_id) is None

    def facts(self):
        return [w for w in self.wmem.values() if self.is_fact(w.id)]

    def read_answer(self, wire_id):
        """What tw.halt would give for this wire: its number, the head word of a nominal, or, for a fact,
        the wire without its id (`kin.grandparent who="Ana" of="Mia"`)."""
        v = self.value(wire_id)
        if v is not None:
            return v
        w = self.wmem[wire_id]
        if w.type.startswith('syntax.'):
            return w.get('head') or w.get('verb') or wire_id
        return str(w).split(' ', 1)[1]

    def fork(self):
        """A copy that can go on by itself: the search and the thinking loop try calls on forks."""
        new = VM(self.kb, self.k, self.capacity, self.ctxt, self.name, self.in_force)
        new.wmem, new.origin, new.proof = dict(self.wmem), dict(self.origin), dict(self.proof)
        new.trace, new._n = list(self.trace), dict(self._n)
        new.halted, new.answer, new.answer_wire = self.halted, self.answer, self.answer_wire
        static = getattr(self, '_static', None)
        if static is not None:                           # the model's cache: shared for the problem's wires
            new._static = dict(static, dynamic=dict(static['dynamic']))
        return new

    def numbers(self):
        return [w for w in self.wmem.values() if self.value(w.id) is not None]

    def words_of(self, wire_id):
        w = self.wmem.get(wire_id)
        return [v for _, v in w.strings()] if w else []

    # ---- the loop ---------------------------------------------------------------------------------
    def call(self, type_, **params):
        return Wire(f"t{self._n['t'] + 1}", type_, [(k, REF, v) for k, v in params.items()])

    def check(self, call):
        """Why the machine would refuse this call, or None. The type mask of the model is built on it."""
        from .twires import TWIRES
        if self.halted:
            return 'the run has ended'
        spec = TWIRES.get(call.type)
        if spec is None:
            return f'unknown TWire {call.type}'
        for key, kind in spec.params:
            ref = call.get(key)
            if ref is None or ref not in self.wmem:
                return f'{call.type}: {key} must refer to a wire of working memory'
            if not spec.accepts(self, kind, ref):
                return f'{call.type}: {key} must be a {kind} wire'
        return None

    def candidates(self, names):
        """The menu: every call of these TWires that the machine accepts now, built from the parameters the
        schema declares. For each parameter, the wires of working memory whose kind it accepts; then every
        combination, one wire per parameter. A call never passes one wire twice; for a commutative TWire
        (a + b = b + a) one order is kept, the one in working-memory order. Returns [(name, {key: id})]."""
        from itertools import product

        from .twires import KINDS, TWIRES
        order = {i: n for n, i in enumerate(self.wmem)}
        out = []
        for name in names:
            spec = TWIRES[name]
            pools = [[i for i in self.wmem if KINDS[kind](self, i)] for _, kind in spec.params]
            for ids in product(*pools):
                if len(set(ids)) < len(ids):
                    continue
                if spec.commutative and [order[i] for i in ids] != sorted(order[i] for i in ids):
                    continue
                params = {key: i for (key, _), i in zip(spec.params, ids)}
                if self.check(self.call(name, **params)) is None:
                    out.append((name, params))
        return out

    def step(self, call):
        from .twires import TWIRES
        why = self.check(call)
        if why:
            raise Refused(why)
        before = (dict(self.wmem), dict(self.origin), dict(self._n), dict(self.proof))
        self._n['t'] += 1
        call.id = f"t{self._n['t']}"
        try:
            made = TWIRES[call.type].run(self, call) or []
        except Refused:                                  # a refused call leaves the machine as it was
            self.wmem, self.origin, self._n, self.proof = before
            raise
        self.trace.append(call)
        if self.halted:
            self.promote()
        return made

    def run(self, choose, max_steps=16):
        """Run until tw.halt. choose(vm) gives the next call, or None to abstain. Returns the answer, or
        None when the run abstained, was refused or reached the step limit."""
        for _ in range(max_steps):
            if self.halted:
                break
            call = choose(self)
            if call is None:
                break
            try:
                self.step(call)
            except Refused:
                break
        return self.answer if self.halted else None

    # ---- provenance and promotion -----------------------------------------------------------------
    def support(self, wire_id):
        """The wires and calls a wire rests on, itself included, oldest first."""
        seen, order = set(), []
        calls = {t.id: t for t in self.trace}

        def visit(i):
            if i in seen:
                return
            seen.add(i)
            w = self.wmem.get(i) or calls.get(i)
            if w is None:
                return
            for _, ref in w.refs():
                visit(ref)
            via = self.origin.get(i)
            if via in calls:
                visit(via)
            order.append(w)
        visit(wire_id)
        return order

    def statement(self, wire_id):
        """The wires of CTXT that hang together with this one through references: one statement."""
        ties = {}
        for w in self.ctxt.values():
            for _, ref in w.refs():
                if ref in self.ctxt:
                    ties.setdefault(w.id, set()).add(ref)
                    ties.setdefault(ref, set()).add(w.id)
        seen, todo = {wire_id}, [wire_id]
        while todo:
            for other in ties.get(todo.pop(), ()):
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
        return [w for w in self.ctxt.values() if w.id in seen]

    def remember(self, sop):
        """Put what was said (a statement, a rule in force, a preference) into CTXT without solving
        anything. Ids get the name of this turn in front."""
        wires = parse(sop) if isinstance(sop, str) else list(sop)
        inside = {w.id for w in wires}
        made = []
        for w in wires:
            new = f'{self.name}.{w.id}'
            slots = [(k, kind, f'{self.name}.{v}' if kind == REF and v in inside else v) for k, kind, v in w.slots]
            self.ctxt[new] = Wire(new, w.type, slots)
            made.append(new)
        return made

    def promote(self):
        """Run-time rule, not a TWire: after tw.halt the answer and everything it rests on go to CTXT. Their
        ids get the name of the problem in front (`p1.r2`), so that the problems of a session do not clash."""
        if self.answer_wire is None:
            return []
        support = self.support(self.answer_wire)
        inside = {w.id for w in support}
        made = []
        for w in support:
            new = f'{self.name}.{w.id}'
            if w.id.startswith('k.') or new in self.ctxt:      # KB wires stay in the KB
                continue
            slots = [(k, kind, f'{self.name}.{v}' if kind == REF and v in inside and not v.startswith('k.') else v)
                     for k, kind, v in w.slots]
            self.ctxt[new] = Wire(new, w.type, slots)
            made.append(new)
        return made

    def circuit(self):
        """The whole run as one circuit: working memory, then the calls."""
        return list(self.wmem.values()) + list(self.trace)
