"""A local cue with explicit scope. No inference from the absence of a cue."""
import csv
from .dialogue import ROOT

BASE=ROOT/'worlds/dialogue'
with (BASE/'affect.csv').open() as f:
    TABLE={r['word']:r for r in csv.DictReader(f)}
with (BASE/'scope.csv').open() as f:
    SCOPE={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}


def observe(wires):
    graph={w.id:w for w in wires}
    clauses=[w for w in wires if w.type=='syntax.clause']
    reason=dict(sign='unknown',owner='unknown')
    if len(clauses)!=1:
        return dict(reason,reason='compound')
    c,=clauses
    if c.get('form')!='declarative':
        return dict(reason,reason='nonstatement')
    subj=graph.get(c.get('subject'))
    if not subj or subj.type!='syntax.nominal':
        return dict(reason,reason='no-subject')
    who=' '.join([*subj.all('dependent'),subj.get('head','')])
    actor=next((role for role in ('speaker','listener') if who.casefold() in SCOPE[role]),'other')
    reason.update(owner=actor,subject=who,subject_wire=subj.id,clause=c.id)
    verb=c.get('verb','').casefold()
    mods=[m.casefold() for m in c.all('modifier')]
    if verb in SCOPE['linking']:
        cues=[m for m in mods if m not in SCOPE['intensity']]
    else:
        cues=[verb]
    if len(cues)!=1 or cues[0] not in TABLE:
        return dict(reason,reason='no-unique-cue')
    word,=cues
    row=TABLE[word]
    reason.update(word=word,positive=int(row['positive']),negative=int(row['negative']),
                  other=int(row['other']),total=int(row['total']),association=row['sign'])
    if c.all('negation') or any(v.casefold() in SCOPE['negation'] for w in wires for _,v in w.strings()):
        return dict(reason,reason='negated')
    if c.all('auxiliary') or any(w.type in ('syntax.coordination','syntax.relation') for w in wires):
        return dict(reason,reason='qualified')
    if actor!='speaker':
        return dict(reason,reason='different-owner')
    return dict(reason,sign=row['sign'],reason='explicit')


def observations(wires):
    """Inspect clauses independently. Do not assign embedded speech to the speaker."""
    graph={w.id:w for w in wires}
    subordinate={w.get('to') for w in wires if w.type=='syntax.relation'}
    subordinate.update(v for w in wires if w.type=='syntax.clause' for k,v in w.refs()
                        if k!='subject' and v in graph and graph[v].type=='syntax.clause')
    out=[]
    for c in wires:
        if c.type!='syntax.clause':
            continue
        local=[c]+[graph[v] for _,v in c.refs() if v in graph and graph[v].type=='syntax.nominal']
        obs=observe(local)
        if c.id in subordinate or any(w.type=='syntax.relation' and w.get('from')==c.id for w in wires):
            obs.update(sign='unknown',reason='embedded-or-qualified')
        out.append(obs)
    return out


def aggregate(items):
    signs={x['sign'] for x in items if x['sign']!='unknown'}
    if len(signs)==1:
        return next(iter(signs))
    return 'mixed' if signs else 'unknown'
