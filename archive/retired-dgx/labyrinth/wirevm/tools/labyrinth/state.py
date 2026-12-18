"""Immutable turn projection. Features use SOP, never a future surface or item id."""
from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache
from itertools import islice
import hashlib
import re
import unicodedata

from ... import corpus, parse

WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
CLOSED = frozenset("""a an the this these those that what whatever which when where why how who whom whose
me i my mine your yours yourself their theirs our ours ourselves he she it him her his hers its we you they them
is are was were be been being am do does did done have has had having can could might may would should must
will shall so up in at by for with from on to of if or then than but and as not no too just very any some much
many all about out more other there here something anything someone everything everyone nothing one yes yeah ok
okay thanks great really like think want know going good well oh hey hi hello sure right fine sorry please
lot kind type sort things thing""".split())
WH = ('why','where','when','who','which','what','how','whose','whom')
NUM = frozenset('one two three four five six seven eight nine ten eleven twelve hundred thousand million'.split())


def norm(s):
    return ' '.join(unicodedata.normalize('NFKC', s).casefold().split())


def digest(text):
    return hashlib.sha256(norm(text).encode()).hexdigest()


def fingerprint(turns):
    return digest('\n'.join(t.text for t in turns))


@dataclass(frozen=True, slots=True)
class Slot:
    value: str
    kind: str
    wire: str
    sentence: int
    path: str


@dataclass(frozen=True, slots=True)
class Turn:
    role: str
    text: str
    form: str
    slots: tuple[Slot, ...]
    words: tuple[str, ...]
    verb: str
    forms: tuple[str, ...]
    sentences: tuple[str, ...]
    readable: bool
    final_words: tuple[str, ...] = ()


@lru_cache(maxsize=24000)
def _sentence(sop):
    if not sop:
        return 'unread', '', (), ()
    ws = parse(sop)
    ids = {w.id for w in ws}
    if not ws or len(ids) != len(ws) or any(k not in ids for w in ws for _, k in w.refs()):
        raise ValueError('incomplete or duplicate sentence-local SOP reference')
    roots = [w for w in ws if w.type == 'syntax.clause']
    adj = defaultdict(list)
    for w in ws:
        for k, j in w.refs():
            adj[w.id].append(('>'+k, j))
            adj[j].append(('<'+k, w.id))
    q = deque((w.id, 'clause') for w in roots)
    paths = {}
    while q:
        x, p = q.popleft()
        if x not in paths:
            paths[x] = p
            q.extend((j, p+k) for k, j in adj[x] if j not in paths)
    words, slots = [], []
    for w in ws:
        for k, s in w.strings():
            x = norm(s)
            words.extend(WORD.findall(x))
            if (k in ('head','verb','modifier','dependent') and 2 <= len(x) <= 40
                    and x not in CLOSED and WORD.fullmatch(s) and not any(c.isdigit() for c in x)):
                slots.append((s, k, w.id, paths.get(w.id, w.type)+'.'+k))
    return (roots[0].get('form', '_') if roots else '_',
            norm(roots[0].get('verb', '')) if roots else '', tuple(words), tuple(slots))


def project(user):
    circuits = tuple(user['circuits'])
    texts = tuple(user.get('texts') or ())
    if texts and len(texts) != len(circuits):
        raise ValueError('one reader circuit per sentence required')
    forms, words, slots = [], [], []
    verb = ''
    for i, sop in enumerate(circuits):
        form, verb, toks, items = _sentence(sop)
        forms.append(form)
        words.extend(toks)
        slots.extend(Slot(v, k, w, i, path) for v,k,w,path in items)
    return Turn(user.get('role','user'), ' '.join(texts), forms[-1] if forms else 'unread',
                tuple(slots), tuple(words), verb, tuple(forms), texts,
                bool(circuits) and all(bool(s and s.strip()) for s in circuits), toks if circuits else ())


def dialogs(modules, max_dialogs=None, *, split='all'):
    """Use WireVM's full-part checksum and compressed-manifest validation."""
    if split not in ('all','train','test'):
        raise ValueError('invalid split')
    def stream():
        for n in modules:
            for uid, part, raw in corpus.load(f'scale-soda-{int(n):04d}'):
                if split == 'all' or split == part:
                    yield uid, [project(t) for t in raw]
    yield from islice(stream(), max_dialogs)


def action(t):
    """Observable move proxies, not intent annotations. No raw text access."""
    if not t.readable:
        return 'unread'
    if t.form == 'interrogative':
        words = t.final_words or t.words
        wh = next((v for v in WH if v in words), 'polar')
        if wh in ('how','what'):
            modifiers = ('long','much','many') if wh == 'how' else ('kind','type','sort')
            tag = next((v for v in modifiers if v in words), '')
            if tag:
                return 'ask.'+wh+'.'+tag
        return 'ask.'+wh
    if t.form == 'imperative':
        return 'directive'
    if t.form == 'fragment' or len(t.words) <= 2:
        return 'brief'
    if len(t.forms) > 1:
        return 'multi'
    return 'statement'


def effect(a, b, c):
    """Mutually exclusive observations on the returning speaker, ordered by priority."""
    if not c.readable:
        return 'unread'
    if any(any(ch.isdigit() for ch in w) or w in NUM for w in c.words):
        return 'quantity'
    if c.form == 'interrogative':
        return 'question'
    old = {s.value.casefold() for t in (a,b) for s in t.slots}
    now = {s.value.casefold() for s in c.slots}
    if now - old:
        return 'extend' if now & old else 'introduce'
    return 'reuse' if now else 'minimal'


def features(h):
    """Each level can be absent at test time. Explicit role and recency, no ids."""
    a = h[-1]
    act = action(a)
    prev = action(h[-2]) if len(h) > 1 else 'start'
    switch = ('other' if h[-2].role != a.role else 'same') if len(h)>1 else 'start'
    keys = ['move/'+act, 'pair/'+switch+'/'+prev+'/'+act]
    if a.verb:
        keys.append('predicate/'+act+'/'+a.verb)
    if len(h) >= 3:
        keys.append('history/'+action(h[-3])+'/'+prev+'/'+act)
    keys.extend('cue/'+w for w in sorted(set(a.words))[:32])
    return keys
