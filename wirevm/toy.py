"""A micro-world of word problems, for the self-learning experiments.

Every problem comes with its text, its answer, its reference program and three twins: the same problem with
other numbers. The templates below write text only. The circuit of a problem is what soplang-nlu reads from
that text (wirevm.reading); nothing in this repository writes syntax wires.

A program is a nested tuple: ('q', i) is the i-th number of the text, ('k', word) a number the knowledge
base holds for a word, and (op, left, right) with op one of + - * / a computation.
"""
import random

from . import reading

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


# ---- sentences: each gives its text. Nothing here says how a sentence is built: soplang-nlu reads it. --------
def s_has(a, x, things):
    return f'{a} has {x} {things}.'


def s_more(rng, a, b, y, things):
    v = rng.choice(['buys', 'finds', 'gets', 'gives'])
    return f'{b} gives {a} {y} more {things}.' if v == 'gives' else f'{a} {v} {y} more {things}.'


def s_less(rng, a, b, y, things):
    v = rng.choice(['loses', 'eats', 'sells', 'gives'])
    return f'{a} gives {y} {things} to {b}.' if v == 'gives' else f'{a} {v} {y} {things}.'


def s_each(rng, box, y, things):
    if rng.random() < 0.5:
        v = rng.choice(['holds', 'has', 'contains'])
        return f'Each {box} {v} {y} {things}.'
    return f'There are {y} {things} in each {box}.'


def s_puts(a, y, boxes):
    return f'{a} puts them equally into {y} {boxes}.'


def s_shares(a, things, y):
    return f'{a} shares the {things} equally among {y} friends.'


def s_boxes_of(a, x, boxes, y, things):
    return f'{a} has {x} {boxes} of {y} {things}.'


def s_dozen(rng, a, x, things):
    v = rng.choice(['buys', 'has', 'bakes'])
    return f'{a} {v} {x} dozen {things}.', v


def s_every_day(rng, a, x, things):
    v = rng.choice(['reads', 'saves', 'makes'])
    return f'{a} {v} {x} {things} every day.', v


def s_pairs(a, x, things):
    return f'{a} has {x} pairs of {things}.'


def s_age(b, d):
    return f'{b} is {d} years old.'


def s_weighs(b, d):
    return f'{b} walks {d} miles every day.'


# ---- questions -----------------------------------------------------------------------------------------
def q_have(things, a, tail=None, verb='have'):
    return f'How many {things} does {a} {verb}' + (f' {tail}' if tail else '') + '?'


def q_in_each(things, box):
    return f'How many {things} are in each {box}?'


def q_each_get(things):
    return f'How many {things} does each friend get?'


def q_they(things):
    return f'How many {things} do they have altogether?'


def q_more_than(things, a, b):
    return f'How many more {things} does {a} have than {b}?'


def q_in_a_week(things, a, verb):
    return f'How many {things} does {a} {verb} in a week?'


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
            text, verb = s_dozen(words(), a, x, things)
            ask = {'buys': 'buy', 'has': 'have', 'bakes': 'bake'}[verb]
            return [text, q_have(things, a, verb=ask)], ('*', ('q', 0), ('k', 'dozen'))
        return make, lambda g: (g.randint(2, 12),)
    if name == 'dozen_sub':
        def draw(g):
            x = g.randint(2, 9)
            return x, g.randint(2, 12 * x - 2)

        def make(x, y):
            text, _ = s_dozen(words(), a, x, things)
            return ([text, s_less(words(), a, b, y, things), q_have(things, a, 'left')],
                    ('-', ('*', ('q', 0), ('k', 'dozen')), ('q', 1)))
        return make, draw
    if name == 'week':
        def make(x):
            text, verb = s_every_day(words(), a, x, things)
            ask = {'reads': 'read', 'saves': 'save', 'makes': 'make'}[verb]
            return [text, q_in_a_week(things, a, ask)], ('*', ('q', 0), ('k', 'week'))
        return make, lambda g: (g.randint(2, 30),)
    if name == 'pairs':
        return (lambda x: ([s_pairs(a, x, things), q_have(things, a)], ('*', ('q', 0), ('k', 'pair')))), \
            lambda g: (g.randint(2, 20),)
    raise ValueError(name)


FAMILIES = ['add', 'sub', 'mul', 'div', 'mul_sub', 'add_div', 'sub_mul', 'two_mul_add', 'two_mul_sub', 'dozen',
            'dozen_sub', 'week', 'pairs']


def numbers_in(sentence):
    """How many numbers a sentence states (its words that are digits)."""
    return sum(word.isdigit() for word in sentence.rstrip('.?').split())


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
            before = sum(numbers_in(sentence) for sentence in sentences[:at])
            numbers.insert(before, d)

            def shift(p):
                if p[0] == 'q':
                    return ('q', p[1] + 1 if p[1] >= before else p[1])
                if p[0] == 'k':
                    return p
                return (p[0], shift(p[1]), shift(p[2]))
            program = shift(program)
        return {'family': name, 'text': ' '.join(sentences), 'numbers': numbers, 'program': program,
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
    return f'{a} is the {rng.choice(PARENT_WORDS)} of {b}.'


def q_who(relation, c):
    return f'Who is the {relation} of {c}?'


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
    return {'family': name, 'text': ' '.join(sentences), 'numbers': [], 'program': None, 'twins': [],
            'answer': f'kin.{relation} who="{answer[0]}" of="{answer[1]}"'}


def dataset(n, seed, families=None, distractor=0.5):
    """n problems, each with the circuit soplang-nlu reads from its text (`sop`; None when the reader gives no
    valid circuit: wirevm.reading)."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        name = rng.choice(families or FAMILIES)
        out.append(kin_problem(rng, name, distractor) if name in LOGIC else problem(rng, name, distractor))
    for p, sop in zip(out, reading.read([p['text'] for p in out])):
        p['sop'] = sop
    return out
