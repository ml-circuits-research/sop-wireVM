"""Read explicitly asserted properties in the user's own turn history, preserving clause references."""
import csv
from .dialogue import ROOT,KB
from .conversation import clauses

with (ROOT/'worlds/dialogue/session.csv').open() as f:
    FORMS={r['key']:set(r['values'].split()) for r in csv.DictReader(f)}


def atoms(wires):
    return {s.casefold() for w in wires for _,s in w.strings()}


def possessive(w,turn):
    if w.type!='syntax.nominal' or not w.get('head'):
        return
    deps=[s.lower() for s in w.all('dependent')]
    if not deps or deps[0] not in FORMS['possessor'] or not set(deps[1:])<=FORMS['qualifier']:
        return
    role='speaker' if deps[0] in KB['speaker'] else 'listener'
    return (turn.get(role),' '.join(deps[1:]+[w.get('head').casefold()]))


def request(wires,turn):
    qs=[w for w in wires if w.type=='syntax.clause']
    if len(qs)!=1 or qs[0].get('form')!='interrogative' or qs[0].all('negation'):
        return
    c=qs[0]
    verb=c.get('verb','').casefold()
    linked={v for _,v in c.refs()}
    targets=[v for w in wires if w.id in linked and (v:=possessive(w,turn))]
    if len(targets)!=1:
        return
    if (verb in FORMS['inquiry'] or
        verb in FORMS['copula']|FORMS['past'] and atoms(wires)&FORMS['interrogative']):
        return targets[0]


def claim(wires,turn):
    """A constrained single property assertion, never an embedded or hypothetical claim."""
    if turn.get('speaker')!='user':
        return
    idx={w.id:w for w in wires}
    cs=[w for w in wires if w.type=='syntax.clause']
    if len(cs)!=1 or cs[0].get('form')!='declarative' or atoms(wires)&FORMS['uncertain']:
        return
    c=cs[0]
    s=idx.get(c.get('subject'))
    prop=s and possessive(s,turn)
    if not prop or any(w.type=='syntax.coordination' for w in wires):
        return
    for link in (w for w in wires if w.type=='syntax.relation'):
        obj=idx.get(link.get('to'))
        if not (link.get('from')==c.id and link.get('marker','').casefold() in FORMS['introductory']
                and obj and obj.get('head','').lower() in FORMS['intro_object']):
            return
    owner,field=prop
    noun=s.get('head').casefold()
    aux=[a.casefold() for a in c.all('auxiliary')]
    verb=c.get('verb','')
    mods=[m for m in c.all('modifier') if m.casefold() not in FORMS['discourse']|FORMS['correction']]
    comps=c.all('complement')
    if aux:
        if (len(aux)!=1 or aux[0] not in FORMS['copula'] or noun not in FORMS['gerund']
            or not verb.lower().endswith('ing') or mods or comps):
            return
        value=verb
    elif verb.casefold() not in FORMS['copula']:
        return
    elif len(comps)==1 and not mods:
        nominal=idx.get(comps[0])
        if not nominal or nominal.type!='syntax.nominal' or not nominal.get('head'):
            return
        value=' '.join(nominal.all('dependent')+[nominal.get('head')])
    elif len(mods)==1 and not comps and noun in FORMS['attribute']:
        value=mods[0]
    else:
        return
    if not value or value.casefold() in FORMS['pronoun']:
        return
    if noun in FORMS['identity'] and not value[0].isupper():
        return
    polarity=not bool(c.all('negation') or atoms(wires)&KB['negation'])
    return dict(owner=owner,field=field,value=value,positive=polarity,
                turn=turn.id,clause=c.id,corrected=bool(atoms(wires)&FORMS['correction']))


def lookup(vm,turn):
    """Return a transient result. Neither a citation nor a hypothesis can write a new fact."""
    sentences=clauses(vm.wmem,turn)
    matcher=vm.kb.get('source_matcher')
    query=matcher.query(sentences[-1],turn) if matcher else request(sentences[-1],turn)
    if not query:
        return None
    prior=sorted((w for w in vm.ctxt.values() if w.type=='dialog.turn' and
                  w.get('speaker')=='user' and int(w.get('index'))<int(turn.get('index'))),
                 key=lambda w:int(w.get('index')),reverse=True)
    timeline=((h,sentences[:-1] if h is turn else clauses(vm.ctxt,h)) for h in [turn,*prior])
    if matcher:
        return matcher.find(query,timeline)
    return resolve(query,([claim(s,h) for s in ss] for h,ss in timeline))


def resolve(query,rows):
    """Newest turn first. Statements within each turn remain in reading order."""
    result=dict(owner=query[0],field=query[1],status='absent')
    denied=set()
    for statements in rows:
        chosen=None
        for row in reversed(statements):
            if not row or (row['owner'],row['field'])!=query:
                continue
            name=row['value'].casefold()
            if not row['positive']:
                denied.add(name)
            elif name not in denied:
                if chosen and name!=chosen['value'].casefold():
                    return dict(result,status='conflict')
                chosen=row
                if chosen['corrected']:
                    break
        if chosen:
            return dict(chosen,status='found')
    return dict(result,status='denied' if denied else 'absent')
