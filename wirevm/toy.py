"""A micro-world of word problems, for the self-learning experiment E1.

Every problem comes with its text, its circuit in the syntax schema of soplang-nlu (what the reader would
hand to the machine), its answer, its reference program and three twins: the same problem with other numbers.
The circuits are written by the templates below, not by the reader; tools/check-toy-circuits.mjs checks them
with soplang-nlu's validateSyntax. E1 measures the learning loop, not the reader.

A program is a nested tuple: ('q', i) is the i-th number of the text, ('k', word) a number the knowledge
base holds for a word, and (op, left, right) with op one of + - * / a computation.
"""
import random

NAMES = ['Ana', 'Dan', 'Mia', 'Tom', 'Ivy', 'Leo', 'Zoe', 'Sam', 'Eva', 'Max', 'Noa', 'Ben']
ITEMS = ['apples', 'pencils', 'books', 'coins', 'cards', 'stickers', 'marbles', 'cookies', 'shells', 'stamps',
         'buttons', 'beads']
BOXES = [('box', 'boxes'), ('bag', 'bags'), ('shelf', 'shelves'), ('pack', 'packs'), ('crate', 'crates'),
         ('jar', 'jars')]

# The knowledge base of the micro-world. Some wires are needed, some are traps (a day has 24 hours, but
# "every day" asks for no multiplication), some carry no number.
KB = '''
@k.dozen k.number word="dozen" value=12
@k.week k.number word="week" value=7 unit="day"
@k.pair k.number word="pair" value=2
@k.day k.number word="day" value=24 unit="hour"
@k.year k.number word="year" value=12 unit="month"
@k.apple k.thing word="apple" kind=fruit
@k.book k.thing word="book" kind=object
@k.coin k.thing word="coin" kind=money
@k.friend k.thing word="friend" kind=person
'''


def nom(i, head, *deps):
    return (i, 'syntax.nominal', [('dependent', d) for d in deps] + [('head', head)])


def clause(i, form, verb, **slots):
    out = [('form', form)]
    for key in ('modifier_before', 'auxiliary'):
        if key in slots:
            out.append((key.split('_')[0], slots[key]))
    out.append(('verb', verb))
    for key in ('subject', 'complement', 'complement2', 'modifier'):
        if key in slots:
            out.append((key.rstrip('2'), slots[key]))
    return (i, 'syntax.clause', out)


def rel(i, marker, frm, to):
    return (i, 'syntax.relation', ([('marker', marker)] if marker else []) + [('from', frm), ('to', to)])


# ---- sentences: each gives (text, wires). A value that starts with $ is a reference. -----------------------
def s_has(a, x, things):
    return f'{a} has {x} {things}.', [clause('c', 'declarative', 'has', subject='$a', complement='$n'),
                                      nom('a', a), nom('n', things, str(x))]


def s_more(rng, a, b, y, things):
    v = rng.choice(['buys', 'finds', 'gets', 'gives'])
    if v == 'gives':
        return f'{b} gives {a} {y} more {things}.', [
            clause('c', 'declarative', 'gives', subject='$b', complement='$a', complement2='$n'),
            nom('b', b), nom('a', a), nom('n', things, str(y), 'more')]
    return f'{a} {v} {y} more {things}.', [clause('c', 'declarative', v, subject='$a', complement='$n'),
                                           nom('a', a), nom('n', things, str(y), 'more')]


def s_less(rng, a, b, y, things):
    v = rng.choice(['loses', 'eats', 'sells', 'gives'])
    if v == 'gives':
        return f'{a} gives {y} {things} to {b}.', [
            clause('c', 'declarative', 'gives', subject='$a', complement='$n'), nom('a', a), nom('n', things, str(y)),
            rel('r', 'to', '$c', '$b'), nom('b', b)]
    return f'{a} {v} {y} {things}.', [clause('c', 'declarative', v, subject='$a', complement='$n'),
                                      nom('a', a), nom('n', things, str(y))]


def s_each(rng, box, y, things):
    if rng.random() < 0.5:
        v = rng.choice(['holds', 'has', 'contains'])
        return f'Each {box} {v} {y} {things}.', [clause('c', 'declarative', v, subject='$b', complement='$n'),
                                                 nom('b', box, 'Each'), nom('n', things, str(y))]
    return f'There are {y} {things} in each {box}.', [
        clause('c', 'declarative', 'are', modifier_before='There', complement='$n'), nom('n', things, str(y)),
        rel('r', 'in', '$c', '$b'), nom('b', box, 'each')]


def s_puts(a, y, boxes):
    return f'{a} puts them equally into {y} {boxes}.', [
        clause('c', 'declarative', 'puts', subject='$a', complement='$t', modifier='equally'), nom('a', a),
        nom('t', 'them'), rel('r', 'into', '$c', '$n'), nom('n', boxes, str(y))]


def s_shares(a, things, y):
    return f'{a} shares the {things} equally among {y} friends.', [
        clause('c', 'declarative', 'shares', subject='$a', complement='$t', modifier='equally'), nom('a', a),
        nom('t', things, 'the'), rel('r', 'among', '$c', '$n'), nom('n', 'friends', str(y))]


def s_boxes_of(a, x, boxes, y, things):
    return f'{a} has {x} {boxes} of {y} {things}.', [
        clause('c', 'declarative', 'has', subject='$a', complement='$n'), nom('a', a), nom('n', boxes, str(x)),
        rel('r', 'of', '$n', '$m'), nom('m', things, str(y))]


def s_dozen(rng, a, x, things):
    v = rng.choice(['buys', 'has', 'bakes'])
    return f'{a} {v} {x} dozen {things}.', [clause('c', 'declarative', v, subject='$a', complement='$n'),
                                            nom('a', a), nom('n', things, str(x), 'dozen')], v


def s_every_day(rng, a, x, things):
    v = rng.choice(['reads', 'saves', 'makes'])
    return f'{a} {v} {x} {things} every day.', [
        clause('c', 'declarative', v, subject='$a', complement='$n'), nom('a', a), nom('n', things, str(x)),
        rel('r', None, '$c', '$d'), nom('d', 'day', 'every')], v


def s_pairs(a, x, things):
    return f'{a} has {x} pairs of {things}.', [
        clause('c', 'declarative', 'has', subject='$a', complement='$n'), nom('a', a), nom('n', 'pairs', str(x)),
        rel('r', 'of', '$n', '$m'), nom('m', things)]


def s_age(b, d):
    return f'{b} is {d} years old.', [clause('c', 'declarative', 'is', subject='$b', complement='$n', modifier='old'),
                                      nom('b', b), nom('n', 'years', str(d))]


def s_weighs(b, d):
    return f'{b} walks {d} miles every day.', [
        clause('c', 'declarative', 'walks', subject='$b', complement='$n'), nom('b', b), nom('n', 'miles', str(d)),
        rel('r', None, '$c', '$d'), nom('d', 'day', 'every')]


# ---- questions -----------------------------------------------------------------------------------------
def q_have(things, a, tail=None, verb='have'):
    text = f'How many {things} does {a} {verb}' + (f' {tail}' if tail else '') + '?'
    slots = dict(auxiliary='does', complement='$n', subject='$a')
    if tail:
        slots['modifier'] = tail
    return text, [clause('c', 'interrogative', verb, **slots), nom('n', things, 'How', 'many'), nom('a', a)]


def q_in_each(things, box):
    return f'How many {things} are in each {box}?', [
        clause('c', 'interrogative', 'are', subject='$n'), nom('n', things, 'How', 'many'),
        rel('r', 'in', '$c', '$b'), nom('b', box, 'each')]


def q_each_get(things):
    return f'How many {things} does each friend get?', [
        clause('c', 'interrogative', 'get', auxiliary='does', complement='$n', subject='$f'),
        nom('n', things, 'How', 'many'), nom('f', 'friend', 'each')]


def q_they(things):
    return f'How many {things} do they have altogether?', [
        clause('c', 'interrogative', 'have', auxiliary='do', complement='$n', subject='$t', modifier='altogether'),
        nom('n', things, 'How', 'many'), nom('t', 'they')]


def q_more_than(things, a, b):
    return f'How many more {things} does {a} have than {b}?', [
        clause('c', 'interrogative', 'have', auxiliary='does', complement='$n', subject='$a'),
        nom('n', things, 'How', 'many', 'more'), nom('a', a), rel('r', 'than', '$c', '$b'), nom('b', b)]


def q_in_a_week(things, a, verb):
    return f'How many {things} does {a} {verb} in a week?', [
        clause('c', 'interrogative', verb, auxiliary='does', complement='$n', subject='$a'),
        nom('n', things, 'How', 'many'), nom('a', a), rel('r', 'in', '$c', '$w'), nom('w', 'week', 'a')]


# ---- families ------------------------------------------------------------------------------------------
# Each family draws its words once and returns make(numbers) -> (sentences, program), draw() -> numbers.
def family(rng, name):
    a, b = rng.sample(NAMES, 2)
    things = rng.choice(ITEMS)
    box, boxes = rng.choice(BOXES)
    seed = rng.random()

    def words():                           # the word choices inside sentences: the same for a problem and its twin
        return random.Random(seed)

    if name == 'add':
        return (lambda x, y: ([s_has(a, x, things), s_more(words(), a, b, y, things), q_have(things, a, 'now')],
                              ('+', ('q', 0), ('q', 1)))), lambda g: (g.randint(3, 60), g.randint(2, 40))
    if name == 'sub':
        def draw(g):
            x = g.randint(8, 80)
            return x, g.randint(2, x - 2)
        return (lambda x, y: ([s_has(a, x, things), s_less(words(), a, b, y, things), q_have(things, a, 'left')],
                              ('-', ('q', 0), ('q', 1)))), draw
    if name == 'mul':
        return (lambda x, y: ([s_has(a, x, boxes), s_each(words(), box, y, things), q_have(things, a)],
                              ('*', ('q', 0), ('q', 1)))), lambda g: (g.randint(2, 12), g.randint(2, 24))
    if name == 'div':
        def draw(g):
            y = g.randint(2, 9)
            return y * g.randint(2, 15), y
        return (lambda x, y: ([s_has(a, x, things), s_puts(a, y, boxes), q_in_each(things, box)],
                              ('/', ('q', 0), ('q', 1)))), draw
    if name == 'mul_sub':
        def draw(g):
            x, y = g.randint(2, 9), g.randint(3, 15)
            return x, y, g.randint(2, x * y - 2)
        return (lambda x, y, z: ([s_has(a, x, boxes), s_each(words(), box, y, things), s_less(words(), a, b, z, things),
                                  q_have(things, a, 'left')], ('-', ('*', ('q', 0), ('q', 1)), ('q', 2)))), draw
    if name == 'add_div':
        def draw(g):
            z = g.randint(2, 8)
            total = z * g.randint(3, 12)
            x = g.randint(2, total - 2)
            return x, total - x, z
        return (lambda x, y, z: ([s_has(a, x, things), s_more(words(), a, b, y, things), s_shares(a, things, z),
                                  q_each_get(things)], ('/', ('+', ('q', 0), ('q', 1)), ('q', 2)))), draw
    if name == 'sub_mul':
        def draw(g):
            x = g.randint(5, 20)
            return x, g.randint(2, x - 2), g.randint(2, 12)
        return (lambda x, y, z: ([s_has(a, x, boxes), s_less(words(), a, b, y, boxes), s_each(words(), box, z, things),
                                  q_have(things, a, 'left')], ('*', ('-', ('q', 0), ('q', 1)), ('q', 2)))), draw
    if name in ('two_mul_add', 'two_mul_sub'):
        def draw(g):
            x, y, z, w = g.randint(2, 9), g.randint(2, 12), g.randint(2, 9), g.randint(2, 12)
            if name == 'two_mul_sub' and x * y <= z * w:
                x, y, z, w = z + 1, w + 1, x, y
            return x, y, z, w
        if name == 'two_mul_add':
            return (lambda x, y, z, w: ([s_boxes_of(a, x, boxes, y, things), s_boxes_of(b, z, boxes, w, things),
                                         q_they(things)],
                                        ('+', ('*', ('q', 0), ('q', 1)), ('*', ('q', 2), ('q', 3))))), draw
        return (lambda x, y, z, w: ([s_boxes_of(a, x, boxes, y, things), s_boxes_of(b, z, boxes, w, things),
                                     q_more_than(things, a, b)],
                                    ('-', ('*', ('q', 0), ('q', 1)), ('*', ('q', 2), ('q', 3))))), draw
    if name == 'dozen':
        def make(x):
            text, wires, verb = s_dozen(words(), a, x, things)
            ask = {'buys': 'buy', 'has': 'have', 'bakes': 'bake'}[verb]
            return [(text, wires), q_have(things, a, verb=ask)], ('*', ('q', 0), ('k', 'dozen'))
        return make, lambda g: (g.randint(2, 12),)
    if name == 'dozen_sub':
        def draw(g):
            x = g.randint(2, 9)
            return x, g.randint(2, 12 * x - 2)

        def make(x, y):
            text, wires, _ = s_dozen(words(), a, x, things)
            return ([(text, wires), s_less(words(), a, b, y, things), q_have(things, a, 'left')],
                    ('-', ('*', ('q', 0), ('k', 'dozen')), ('q', 1)))
        return make, draw
    if name == 'week':
        def make(x):
            text, wires, verb = s_every_day(words(), a, x, things)
            ask = {'reads': 'read', 'saves': 'save', 'makes': 'make'}[verb]
            return [(text, wires), q_in_a_week(things, a, ask)], ('*', ('q', 0), ('k', 'week'))
        return make, lambda g: (g.randint(2, 30),)
    if name == 'pairs':
        return (lambda x: ([s_pairs(a, x, things), q_have(things, a)], ('*', ('q', 0), ('k', 'pair')))), \
            lambda g: (g.randint(2, 20),)
    raise ValueError(name)


FAMILIES = ['add', 'sub', 'mul', 'div', 'mul_sub', 'add_div', 'sub_mul', 'two_mul_add', 'two_mul_sub', 'dozen',
            'dozen_sub', 'week', 'pairs']


def assemble(sentences):
    """One circuit for the whole text, wires renamed w1, w2, ... as soplang-nlu's reader does for a text of
    several sentences."""
    lines, n = [], 0
    for _, wires in sentences:
        name = {}
        for local, _, _ in wires:
            n += 1
            name[local] = f'w{n}'
        for local, type_, slots in wires:
            parts = [f'@{name[local]} {type_}']
            for key, value in slots:
                if key == 'form':
                    parts.append(f'form={value}')
                elif value.startswith('$'):
                    parts.append(f'{key}=${name[value[1:]]}')
                else:
                    parts.append(f'{key}="{value}"')
            lines.append(' '.join(parts))
    return ' '.join(t for t, _ in sentences), '\n'.join(lines)


def evaluate(program, numbers, kb):
    if program[0] == 'q':
        return float(numbers[program[1]])
    if program[0] == 'k':
        return float(kb[program[1]])
    a, b = evaluate(program[1], numbers, kb), evaluate(program[2], numbers, kb)
    return a + b if program[0] == '+' else a - b if program[0] == '-' else a * b if program[0] == '*' else a / b


KB_VALUES = {'dozen': 12, 'week': 7, 'pair': 2, 'day': 24, 'year': 12}


def problem(rng, name=None, distractor=0.5, twins=3):
    """One problem and its twins: the same words, other numbers."""
    name = name or rng.choice(FAMILIES)
    make, draw = family(rng, name)
    other = rng.choice(NAMES)
    kind = rng.choice(['age', 'walk'])
    put = rng.random() < distractor
    where = rng.random()

    def build(numbers, d):
        sentences, program = make(*numbers)
        numbers = list(numbers)
        if put:
            extra = s_age(other, d) if kind == 'age' else s_weighs(other, d)
            at = int(where * len(sentences))                 # before the question, anywhere
            sentences.insert(at, extra)
            before = sum(value.isdigit() for _, wires in sentences[:at] for _, _, slots in wires
                         for _, value in slots)
            numbers.insert(before, d)

            def shift(p):
                if p[0] == 'q':
                    return ('q', p[1] + 1 if p[1] >= before else p[1])
                if p[0] == 'k':
                    return p
                return (p[0], shift(p[1]), shift(p[2]))
            program = shift(program)
        text, sop = assemble(sentences)
        return {'family': name, 'text': text, 'sop': sop, 'numbers': numbers, 'program': program,
                'answer': evaluate(program, numbers, KB_VALUES)}
    first = build(draw(rng), rng.randint(5, 40))
    first['twins'] = []
    for _ in range(twins):
        twin = build(draw(rng), rng.randint(5, 40))
        first['twins'].append({'numbers': twin['numbers'], 'answer': twin['answer'], 'text': twin['text']})
    return first


# ---- a second micro-world: family relations, solved by a rule engine (worlds/kin/rules.sop) -----------------
LOGIC = ['kin_grand', 'kin_sibling', 'kin_uncle']
PARENT_WORDS = ['mother', 'father', 'parent']


def s_parent(rng, a, b):
    word = rng.choice(PARENT_WORDS)
    return f'{a} is the {word} of {b}.', [
        clause('c', 'declarative', 'is', subject='$s', complement='$m'), nom('s', a), nom('m', word, 'the'),
        rel('r', 'of', '$m', '$o'), nom('o', b)]


def q_who(relation, c):
    return f'Who is the {relation} of {c}?', [
        clause('c', 'interrogative', 'is', subject='$w', complement='$m'), nom('w', 'Who'), nom('m', relation, 'the'),
        rel('r', 'of', '$m', '$o'), nom('o', c)]


def kin_problem(rng, name, distractor=0.5):
    """A problem whose answer is a fact: `kin.grandparent who="Ana" of="Mia"`."""
    a, b, c, d, e = rng.sample(NAMES, 5)
    if name == 'kin_grand':
        facts, relation, answer = [(a, b), (b, c)], 'grandparent', (a, c)
    elif name == 'kin_sibling':
        facts, relation, answer = [(a, b), (a, c)], 'sibling', (b, c)
    elif name == 'kin_uncle':
        facts, relation, answer = [(a, b), (a, d), (d, c)], 'uncle', (b, c)
    else:
        raise ValueError(name)
    if rng.random() < distractor:
        facts.append((e, rng.choice([x for x in NAMES if x not in (a, b, c, d, e)])))
    rng.shuffle(facts)
    sentences = [s_parent(rng, x, y) for x, y in facts] + [q_who(relation, c)]
    text, sop = assemble(sentences)
    return {'family': name, 'text': text, 'sop': sop, 'numbers': [], 'program': None, 'twins': [],
            'answer': f'kin.{relation} who="{answer[0]}" of="{answer[1]}"'}


def dataset(n, seed, families=None, distractor=0.5):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        name = rng.choice(families or FAMILIES)
        out.append(kin_problem(rng, name, distractor) if name in LOGIC else problem(rng, name, distractor))
    return out
