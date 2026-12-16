"""A candidate detail must be a typed argument of a single, direct event in the user message."""
import re
from . import session,feeling,focus,dialogue

TOKEN=re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)?")


def argument(wires):
    cs=[w for w in wires if w.type=='syntax.clause']
    if len(cs)!=1 or cs[0].get('form')!='declarative' or cs[0].all('negation'):
        return
    if focus.tokens(wires)&(session.FORMS['uncertain']|feeling.SCOPE['negation']):
        return
    graph={w.id:w for w in wires}
    c=cs[0]
    verb=c.get('verb','').lower()
    actor=graph.get(c.get('subject'))
    if not verb or not actor or actor.get('head','').lower() not in (dialogue.KB['speaker'] & feeling.SCOPE['speaker']) or actor.all('dependent'):
        return
    targets=[('complement',k) for k in c.all('complement')]
    for rel in wires:
        if rel.type=='syntax.coordination':
            return
        if rel.type!='syntax.relation':
            continue
        marker=rel.get('marker','').lower()
        obj=graph.get(rel.get('to'))
        if not obj or rel.get('from')!=c.id:
            return
        if marker in session.FORMS['introductory'] and obj.get('head','').lower() in session.FORMS['intro_object']:
            continue
        targets.append((marker,obj.id))
    if len(targets)!=1:
        return
    role,k=targets[0]
    obj=graph.get(k)
    if not obj or obj.type!='syntax.nominal':
        return
    name=obj.get('head','')
    if not name.isalpha() or len(name)<4 or name.casefold() in feeling.SCOPE['pronouns']|session.FORMS['pronoun']:
        return
    deps=[s.lower() for s in obj.all('dependent')]
    if len(deps)>1 or deps and deps[0] not in feeling.SCOPE['indefinite']|session.FORMS['possessor']:
        return
    if c.all('modifier'):
        return
    form='proper' if name[0].isupper() else 'ends-s' if name.endswith('s') else 'common'
    key='|'.join([*map(str.lower,c.all('auxiliary')),verb,role,*deps,form])
    return key,name,c.id,obj.id


def bind(text,wires,value):
    matches=[m for m in TOKEN.finditer(text) if m[0].casefold()==value.casefold()]
    heads=[w for w in wires if w.type=='syntax.nominal' and w.get('head','').casefold()==value.casefold()]
    if len(matches)==len(heads)==1:
        m=matches[0]
        return text[:m.start()]+'{}'+text[m.end():]
