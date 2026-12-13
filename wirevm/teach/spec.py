"""A teaching spec, read from SOP wires (types: schemas/teach/teach.sop), and the problems it generates.

A spec is the creative part of teaching a TWire: a few templates whose sentences need it, a few contrast
templates that look alike and must not use it, word slots, number ranges, the formula of each answer and the
twin rule. generate() turns it into problems in the micro-world's own form (wirevm/toy.py): the text, the
circuit a reader would hand to the machine (toy.nom, toy.clause, toy.rel, toy.assemble), the answer, and twins
(the same words with other numbers), deterministically from a seed.

Splits:
  train          train templates, train words
  test_numbers   train templates, train words, texts not in train: held out by numbers only
  test_words     train templates, the words of `test=` items only: held out by word choice
  test_wording   test templates (split=test): held out by wording
  probe          probe templates (split=probe): problems written to break a shortcut the model may have
                 learned instead of the wording (a number pattern, say). Never trained on, no twins, no
                 trace needed: only answered in closed loop and reported.
"""
import random
import re
from dataclasses import dataclass, field

from .. import toy
from ..sop import parse
from . import formula

SPLITS = ('train', 'test_numbers', 'test_words', 'test_wording', 'probe')
LISTS = {'NAMES': toy.NAMES, 'ITEMS': toy.ITEMS, 'BOXES': ['/'.join(b) for b in toy.BOXES]}
SLOT = re.compile(r'\{(\w+)(?:\.(\d))?\}')


class SpecError(ValueError):
    pass


@dataclass
class Template:
    id: str
    use: bool
    split: str
    numbers: dict                      # slot -> (low, high)
    answer: str
    require: str = None
    vary: list = None                  # the twin rule: the number slots a twin draws again
    flip: str = None                   # and a condition the first twin must give the other truth value
    sentences: list = field(default_factory=list)


@dataclass
class Spec:
    name: str
    twire: str
    plugin: str
    max_ops: int
    twins: int
    contrast: float
    distractor: float
    words: dict                        # slot -> {'train': [...], 'test': [...], 'list': name}
    templates: list
    seeds: list
    path: str = None

    def template(self, tid):
        return next(t for t in self.templates if t.id == tid)


def _ranges(text, where):
    out = {}
    for part in text.split():
        m = re.fullmatch(r'(\w+)=(-?\d+)\.\.(-?\d+)', part)
        if not m:
            raise SpecError(f'{where}: numbers must read "x=10..99 y=3..9", not "{part}"')
        out[m.group(1)] = (int(m.group(2)), int(m.group(3)))
    return out


def _pairs(text, where):
    out = {}
    for part in text.split():
        key, eq, value = part.partition('=')
        if not eq:
            raise SpecError(f'{where}: expected slot=value, got "{part}"')
        out[key] = value
    return out


def load(path):
    with open(path, encoding='utf-8') as fh:
        wires = parse(fh.read())
    heads = [w for w in wires if w.type == 'teach.spec']
    if len(heads) != 1:
        raise SpecError(f'{path}: exactly one teach.spec wire is needed, found {len(heads)}')
    h = heads[0]
    words = {}
    for w in wires:
        if w.type != 'teach.words':
            continue
        items = list(LISTS[w.get('from')]) if w.get('from') else []
        for v in w.all('values'):
            items += v.split()
        test = (w.get('test') or '').split()
        train = [x for x in items if x not in test]
        if not train:
            raise SpecError(f'@{w.id}: no training items left')
        words[w.get('slot')] = {'train': train, 'test': test, 'list': w.get('from') or w.id}
    templates = []
    for w in wires:
        if w.type != 'teach.template':
            continue
        t = Template(w.id, w.get('use') == 'true', w.get('split'), _ranges(w.get('numbers'), w.id), w.get('answer'),
                     w.get('require'), (w.get('vary') or '').split() or None, w.get('flip'))
        if t.split not in ('train', 'test', 'probe'):
            raise SpecError(f'@{w.id}: split must be train, test or probe')
        t.sentences = [s for s in wires if s.type == 'teach.sentence' and s.get('of') == (w.get('like') or w.id)]
        if not t.sentences or not t.sentences[-1].get('text').endswith('?'):
            raise SpecError(f'@{w.id}: needs sentences, the last one a question')
        for f in [t.answer] + [x for x in (t.require, t.flip) if x]:
            unknown = formula.names(f) - set(t.numbers)
            if unknown:
                raise SpecError(f'@{w.id}: "{f}" uses {sorted(unknown)}, which are not number slots')
        for s in t.sentences:
            for slot, _ in SLOT.findall(' '.join(v for _, v in s.strings())):
                if slot not in t.numbers and slot not in words:
                    raise SpecError(f'@{s.id}: {{{slot}}} is neither a number slot nor a word slot')
        templates.append(t)
    if not any(t.use and t.split == 'train' for t in templates):
        raise SpecError(f'{path}: no train template uses the TWire')
    seeds = [w for w in wires if w.type == 'teach.seed']
    for w in seeds:
        t = next((t for t in templates if t.id == w.get('of')), None)
        if t is None or t.split != 'train':
            raise SpecError(f'@{w.id}: a seed belongs to a train template (of=), not {w.get("of")}')
    return Spec(h.id, h.get('twire'), h.get('plugin'), int(h.get('max_ops') or 2), int(h.get('twins') or 3),
                float(h.get('contrast')), float(h.get('distractor') or 0), words, templates, seeds, path)


# ---- rendering: a template with words and numbers as text and circuit -------------------------------------
def fill(text, words, numbers):
    def one(m):
        slot, form = m.group(1), m.group(2)
        if slot in numbers:
            return str(numbers[slot])
        forms = words[slot].split('/')
        return forms[int(form) - 1] if form else forms[0]
    return SLOT.sub(one, text)


def sentence(s, words, numbers):
    """(text, wires) of one teach.sentence, in the form wirevm/toy.py's sentences have."""
    f = lambda raw: fill(raw, words, numbers)                                       # noqa: E731
    text = f(s.get('text'))
    nominals, n = [], [0]

    def phrase(raw):
        n[0] += 1
        local = f'n{n[0]}'
        parts = f(raw).split()
        nominals.append(toy.nom(local, parts[-1], *parts[:-1]))
        return '$' + local

    def relation(spec, frm):
        marker, _, raw = spec.partition(':')
        marker = marker.strip()
        n[0] += 1
        nominals.append(toy.rel(f'r{n[0]}', None if marker in ('', '_') else marker, frm, f'$n{n[0] + 1}'))
        phrase(raw)

    slots = {}
    for key in ('subject', 'complement', 'complement2'):
        if s.get(key):
            slots[key] = phrase(s.get(key))
    for key, as_ in (('before', 'modifier_before'), ('auxiliary', 'auxiliary'), ('modifier', 'modifier')):
        if s.get(key):
            slots[as_] = f(s.get(key))
    for spec in s.all('crel'):
        if 'complement' not in slots:
            raise SpecError(f'@{s.id}: crel needs a complement')
        relation(spec, slots['complement'])
    for spec in s.all('rel'):
        relation(spec, '$cl')
    form = s.get('form') or ('interrogative' if text.endswith('?') else 'declarative')
    return text, [toy.clause('cl', form, f(s.get('verb')), **slots)] + nominals


def words_of_text(text):
    return set(re.findall(r"[\w']+", text.lower()))


def circuit_in_text(sentences):
    """Every word the circuit holds is a word of its sentence: the circuit says nothing the text does not."""
    for text, wires in sentences:
        have = words_of_text(text)
        for _, _, slots in wires:
            for key, value in slots:
                if key != 'form' and not value.startswith('$') and not words_of_text(value) <= have:
                    return False
    return True


def render(t, words, numbers, distractor):
    """One problem of template t: {'text', 'sop', 'answer', 'circuit_in_text'}. distractor: None or
    (kind, name, value, position): one more sentence whose number is not needed, before the question."""
    sentences = [sentence(s, words, numbers) for s in t.sentences]
    if distractor:
        kind, name, value, at = distractor
        extra = toy.s_age(name, value) if kind == 'age' else toy.s_weighs(name, value)
        sentences.insert(min(at, len(sentences) - 1), extra)
    text, sop = toy.assemble(sentences)
    return {'text': text, 'sop': sop, 'answer': float(formula.evaluate(t.answer, numbers)),
            'circuit_in_text': circuit_in_text(sentences)}


# ---- generation ---------------------------------------------------------------------------------------------
def _draw_numbers(t, rng, keep=None, vary=None):
    for _ in range(2000):
        numbers = {k: (keep[k] if keep and k not in vary else rng.randint(lo, hi)) for k, (lo, hi) in t.numbers.items()}
        try:
            ok = not t.require or formula.evaluate(t.require, numbers)
        except formula.FormulaError:
            ok = False
        if ok:
            return numbers
    raise SpecError(f'@{t.id}: require="{t.require}" is (almost) never met in the ranges {t.numbers}')


def _draw_words(spec, t, rng, test_words):
    used = set(SLOT.findall(' '.join(v for s in t.sentences for _, v in s.strings())))
    words, taken = {}, set()
    for slot, _ in sorted(used):
        if slot in t.numbers or slot in words:
            continue
        pool = spec.words[slot]['test'] if test_words and spec.words[slot]['test'] else spec.words[slot]['train']
        free = [x for x in pool if (spec.words[slot]['list'], x) not in taken] or pool
        words[slot] = rng.choice(free)
        taken.add((spec.words[slot]['list'], words[slot]))
    return words


def held_out_items(spec):
    """Every form of every test= item: words a training text must not contain."""
    return {form for w in spec.words.values() for item in w['test'] for form in item.split('/')}


def make(spec, t, words, numbers, rng, split, pid, distractor_share=None):
    """A problem and its twins, by the twin rule of t."""
    distractor = None
    if rng.random() < (spec.distractor if distractor_share is None else distractor_share):
        avoid = set(words.values()) | (set() if split == 'test_words' else held_out_items(spec))
        others = [x for x in toy.NAMES if x not in avoid]
        distractor = [rng.choice(['age', 'walk']), rng.choice(others), rng.randint(5, 40), rng.randint(0, len(t.sentences) - 1)]
    p = render(t, words, numbers, distractor)
    p.update({'id': pid, 'twire': spec.twire, 'template': t.id, 'use': t.use, 'split': split, 'words': words,
              'numbers': numbers, 'distractor': distractor, 'twins': []})
    vary = t.vary or list(t.numbers)
    flipped = formula.evaluate(t.flip, numbers) if t.flip else None
    for k in range(0 if split == 'probe' else spec.twins):
        for _ in range(500):
            nums = _draw_numbers(t, rng, numbers, vary)
            d = distractor[:2] + [rng.randint(5, 40)] + distractor[3:] if distractor else None
            twin = render(t, words, nums, d)
            if abs(twin['answer'] - p['answer']) > 1e-9 and (k > 0 or not t.flip or formula.evaluate(t.flip, nums) != flipped):
                break
        else:
            raise SpecError(f'@{t.id}: the twin rule (vary={vary}, flip={t.flip}) never gives another answer')
        p['twins'].append({'numbers': nums, 'distractor': d, 'text': twin['text'], 'sop': twin['sop'],
                           'answer': twin['answer']})
    return p


def seed_problems(spec, rng):
    """The hand-written seeds, rendered; each must give its own text and answer."""
    out = []
    for n, w in enumerate(spec.seeds):
        t = spec.template(w.get('of'))
        words = _pairs(w.get('words'), w.id)
        numbers = {k: int(v) for k, v in _pairs(w.get('numbers'), w.id).items()}
        p = make(spec, t, words, numbers, rng, 'train', f'{spec.name}-seed-{n + 1}', distractor_share=0)
        p['seed_wire'] = w.id
        p['seed_text'] = w.get('text')
        p['seed_answer'] = float(w.get('answer'))
        out.append(p)
    return out


def generate(spec, counts, seed):
    """{split: [problem]} with counts {split: n}. Texts are unique across all splits."""
    out, seen = {}, set()
    rng = random.Random(f'{spec.name}:seeds:{seed}')
    out['train'] = seed_problems(spec, rng)
    seen.update(p['text'] for p in out['train'])
    for split in SPLITS:
        rng = random.Random(f'{spec.name}:{split}:{seed}')
        pool = [t for t in spec.templates if t.split == {'test_wording': 'test', 'probe': 'probe'}.get(split, 'train')]
        roles = {True: [t for t in pool if t.use], False: [t for t in pool if not t.use]}
        problems = out.setdefault(split, [])
        if not pool:
            continue
        tries = 0
        while len(problems) < counts.get(split, 0):
            tries += 1
            if tries > 50 * counts[split] + 100:
                raise SpecError(f'{split}: cannot make {counts[split]} different problems; widen the ranges or add words')
            use = not (roles[False] and rng.random() < spec.contrast) or not roles[True]
            t = rng.choice(roles[use])
            words = _draw_words(spec, t, rng, split == 'test_words')
            p = make(spec, t, words, _draw_numbers(t, rng), rng, split, f'{spec.name}-{split}-{len(problems) + 1}')
            if p['text'] in seen:
                continue
            seen.add(p['text'])
            problems.append(p)
    return out
