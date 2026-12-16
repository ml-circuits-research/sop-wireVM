"""Structural eligibility for the dialogue policy. Historical E53 coverage keeps its original rules."""
import csv,io
from zipfile import ZipFile
from . import focus,dialogue
from .feeling import SCOPE,TABLE

BASE=dialogue.ROOT/'worlds/dialogue'
with (BASE/'constraints.csv').open() as f:
    C={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}
with ZipFile(BASE/'english-verbs.zip') as pack:
    VERBS={r['form']:r['tense'] for name in pack.namelist() if name.endswith('.csv')
           for r in csv.DictReader(io.StringIO(pack.read(name).decode()))}


def tense(c):
    form=(c.all('auxiliary')+[c.get('verb','')])[0].casefold()
    for role,name in [('future','future'),('past_aux','past'),('present','present'),('ambiguous','unknown')]:
        if form in C[role]:
            return name
    return VERBS.get(form,'unknown')


def courtesy(wires,role):
    literal={v.casefold() for w in wires for v in w.all('discourse')}
    if literal & C[role]:
        return True
    forms={w.get('form') for w in wires if w.type=='syntax.clause'}
    if not forms.issubset({'fragment','imperative'}):
        return False
    tokens=focus.tokens(wires)
    return bool(tokens&C[role]) or any(set(p.split('+'))<=tokens for p in C[role+'_pair'])


def eligible(wires,act):
    if act in ('greet','bye'):
        return courtesy(wires,'greeting' if act=='greet' else 'farewell')
    if act.startswith('self-'):
        return bool(focus.tokens(wires) & focus.WORDS['listener']) and any(
            w.get('form')=='interrogative' for w in wires)
    return True


def event(sentence):
    root=focus.anchor(sentence,tense,C['time_marker'])
    if not root:
        return None
    if root['tense']=='unknown':
        root['gaps']=[gap for gap in root['gaps'] if gap=='why']
    return root


def affect(wires):
    """Set-valued lexical evidence. Report contrast and negation instead of flipping unknowns."""
    spans=[]
    for w in wires:
        if w.type=='syntax.coordination' and w.get('conjunction','').lower() in C['contrast']:
            spans=[]
        if w.type=='syntax.clause' and set(v.lower() for v in w.all('discourse'))&C['contrast']:
            spans=[]
        spans.append(w)
    words=focus.tokens(spans)
    if words&SCOPE['negation'] or any(w.all('negation') for w in spans):
        return 'negated'
    signs={TABLE[w]['sign'] for w in words if w in TABLE}
    return next(iter(signs)) if len(signs)==1 else 'mixed' if signs else 'unknown'
