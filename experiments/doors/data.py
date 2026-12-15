"""The E72 material as door sessions: earlier turns, a request, and the route a solution gives.

Texts, splits and labels are those published for E72 (sop-llm-dataset, toolVSS/support-*): 47 training roles, 12
calibration roles, 20 test roles, with disjoint names. Every circuit is the stored rVSS reading
(toolVSS/support-syntax-v1). Nothing here is seen by the model: the labels below are the simulator's.

A session is {'earlier': [text], 'request': text, 'tie': index of the latest earlier turn that mentions the asked
role of that owner (None when there is none), 'answer': whether that turn states who holds the role, ...}.
build() turns it into a machine and the calls of the solution: the tie when there is a mention, then the end,
on the reached statement when it answers and on the question when it does not.
"""
import csv
import glob
import gzip
import os
from pathlib import Path

from wirevm.corpus import multiline
from wirevm.tools import doors

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get('SOP_LLM_DATASET', ROOT.parent / 'sop-llm-dataset'))
SUPPORT = ('direct', 'reverse', 'aside', 'correction')          # the fact kinds that state the role's holder
OTHER = ('denial', 'reported', 'hedged', 'action', 'comparison', 'uncertain', 'nonfact')
POSSESSIVE = {'0': 'my', '1': 'your'}                           # the simulator's own words for the two owners

csv.field_size_limit(10 ** 9)


def rows(domain):
    paths = sorted(glob.glob(str(DATA / 'dataset' / 'toolVSS' / domain / 'part-*.csv.gz')))
    if not paths:
        raise FileNotFoundError(f'{domain}: clone sop-llm-dataset beside this checkout or set SOP_LLM_DATASET')
    for path in paths:
        with gzip.open(path, 'rt', newline='') as fh:
            yield from csv.DictReader(fh)


_SYNTAX = {}


def syntax(text):
    if not _SYNTAX:
        _SYNTAX.update((r['input'], multiline(r['syntax'])) for r in rows('support-syntax-v1'))
    return _SYNTAX[text]


class Bank:
    """The facts and questions of one split, by role and owner."""
    def __init__(self, domain):
        self.facts, self.questions = {}, {}
        for r in rows(domain):
            key = (r['field'], r['owner'])
            if r['task'] == 'fact':
                self.facts.setdefault(key, {})[r['kind']] = (r['text'], r['value'])
            else:
                self.questions.setdefault(key, {}).setdefault(r['kind'], []).append(r['text'])
        self.fields = sorted({field for field, _ in self.facts})


def sample(bank, rng):
    """One training session about a role f of an owner o, with a second role g and the other owner as
    distractors. Kinds of session, by what a solution must do:
      answer    an identity question and a statement that supports it
      update    two supporting statements for the same role: the later one holds
      weak      an identity question, but the role is only denied, reported, hedged, acted on, compared, asked
      absent    an identity question and no statement about the role
      unasked   a question that does not ask who holds the role, with or without a supporting statement
    """
    f, g = rng.sample(bank.fields, 2)
    o = rng.choice('01')
    other = '1' if o == '0' else '0'
    kind = rng.choices(['answer', 'update', 'weak', 'absent', 'unasked'], [40, 12, 14, 14, 20])[0]
    asked = 'unrelated' if kind == 'unasked' else 'identity'
    target = []                                                  # the statements about (f, o), in order
    if kind in ('answer', 'unasked'):
        if kind == 'answer' or rng.random() < 0.7:
            target = [rng.choice(SUPPORT)]
    elif kind == 'update':
        target = rng.sample(SUPPORT, 2)
    elif kind == 'weak':
        target = [rng.choice(OTHER)]
    turns = [((f, o), k) for k in target]
    for key in ((f, other), (g, o), (g, other)):
        if rng.random() < 0.75:
            turns.append((key, rng.choice(SUPPORT) if rng.random() < 0.6 else rng.choice(OTHER)))
    rng.shuffle(turns)
    about = [i for i, (key, _) in enumerate(turns) if key == (f, o)]
    request = rng.choice(bank.questions[(f, o)][asked])
    return dict(earlier=[bank.facts[key][k][0] for key, k in turns], request=request, field=f, owner=o, kind=kind,
                tie=about[-1] if about else None, answer=kind in ('answer', 'update'),
                detail=target[0] if kind == 'weak' else ('same word' if f in request else 'another word'))


def trials():
    """The 1,280 frozen test trials, each with its source present and with that statement alone removed."""
    for r in rows('support-test-v1'):
        statements, target = [r[f's{k}'] for k in range(4)], int(r['target'])
        base = dict(id=r['id'], field=r['field'], owner=r['owner'], request=r['question'], value=r['value'],
                    renamed=r['renamed'], pattern=r['pattern'], inverted=r['inverted'], swap=r['swap'])
        yield (dict(base, earlier=statements, tie=target, answer=True),
               dict(base, earlier=statements[:target] + statements[target + 1:], tie=None, answer=False))


def controls():
    """The 400 E72 controls: a changed value must be followed (expected), everything else must stay open."""
    for r in rows('support-controls-v1'):
        earlier = [r['first']] + ([r['second']] if r['second'] else [])
        yield dict(earlier=earlier, request=r['question'], field=r['field'], owner=r['owner'], kind=r['kind'],
                   value=r['expected'], tie=len(earlier) - 1, answer=bool(r['expected']))


def asked_word(session):
    """The word by which the request names the role: the head of its nominal with the owner's possessive."""
    from wirevm.sop import parse
    word = POSSESSIVE[session['owner']]
    heads = [w.get('head', '').casefold() for w in parse(syntax(session['request']))
             if w.type == 'syntax.nominal' and word in [d.casefold() for d in w.all('dependent')]]
    if len(heads) != 1:
        raise LookupError(session['request'])
    return heads[0]


_SENSES = []


def related(a, b):
    """Evidence that two role words name one role: the same word, or a WordNet 3.1 noun sense they share."""
    if a == b:
        return 'same word'
    if not _SENSES:
        from wirevm.tools.ontology import NounGraph
        _SENSES.append(NounGraph().senses)
    return 'shared sense' if _SENSES[0].get(a, set()) & _SENSES[0].get(b, set()) else None


def build(session, extra=(), vm=doors.DoorVM):
    """(machine, calls, expected): the machine with every turn in working memory, the solution as calls, and the
    clause a right run ends on. extra: [(position, text)] turns inserted for a load test."""
    earlier, tie = list(session['earlier']), session['tie']
    for position, text in sorted(extra, reverse=True):
        earlier.insert(position, text)
        if tie is not None and position <= tie:
            tie += 1
    m, ids = doors.machine([syntax(t) for t in earlier], syntax(session['request']), vm=vm)
    ask = next(i for i in ids[-1] if m.wmem[i].type == 'syntax.clause' and m.wmem[i].get('form') == 'interrogative')
    if tie is None:
        return m, [('tool.halt', {'answer': ask})], ask
    to = next(i for i in ids[tie] if m.wmem[i].type == 'syntax.nominal'
              and m.wmem[i].get('head', '').casefold() == session['field'])
    clause = next(i for i in ids[tie] if m.wmem[i].type == 'syntax.clause' and to in [v for _, v in m.wmem[i].refs()])
    if session['answer'] and session.get('value'):
        heads = [m.wmem[v].get('head') for _, v in m.wmem[clause].refs() if v != to]
        if session['value'] not in heads:
            raise ValueError(f"{session}: the source turn does not hold {session['value']}")
    word = POSSESSIVE[session['owner']]
    mention = [i for i in ids[-1] if m.wmem[i].type == 'syntax.nominal'
               and word in [d.casefold() for d in m.wmem[i].all('dependent')]]
    if len(mention) != 1:
        raise LookupError(session['request'])
    end = clause if session['answer'] else ask
    return m, [('tool.refer', {'mention': mention[0], 'to': to}), ('tool.halt', {'answer': end})], end
