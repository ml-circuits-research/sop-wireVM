"""Content-bearing questions use only the current speaker's predicate and its own argument."""
import csv
from . import dialogue,feeling,focus,session

with (dialogue.ROOT/'worlds/dialogue/question-roles.csv').open() as f:
    ROLES={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}


def subject(c,graph,role):
    actor=graph.get(c.get('subject'))
    return bool(actor and actor.type=='syntax.nominal' and not actor.all('dependent') and
                actor.get('head','').lower() in ROLES[role])


def signature(c):
    return ' '.join(s.lower() for s in c.all('auxiliary')+c.all('verb'))


def argument(wires):
    """Immutable source IDs accompany the learned surface key, even for an infinitival complement."""
    graph={w.id:w for w in wires}
    clauses=[w for w in wires if w.type=='syntax.clause']
    if not clauses or len(clauses)>2 or any(w.type=='syntax.coordination' for w in wires):
        return
    if any(c.all('negation') for c in clauses):
        return
    words=focus.tokens(wires)
    if words & (session.FORMS['uncertain'] | feeling.SCOPE['negation'] | focus.WORDS['avoid']):
        return
    roots=[c for c in clauses if c.get('form')=='declarative' and subject(c,graph,'subject')]
    if len(roots)!=1:
        return
    root=event=roots[0]
    aspect=''
    links=[w for w in wires if w.type=='syntax.relation']
    if len(clauses)==2:
        sub=next(c for c in clauses if c.id!=root.id)
        if root.get('verb','').lower() not in ROLES['aspect'] or sub.get('subject') or sub.get('form')!='nonfinite':
            return
        if any(k!=sub.id for k in root.all('complement')):
            return
        if sub.id not in root.all('complement') and not any(
                w.get('from')==root.id and w.get('to')==sub.id for w in links):
            return
        event=sub
        aspect=signature(root)
    verb=event.get('verb','').lower()
    if not verb or verb in feeling.SCOPE['linking']:
        return
    targets=[('direct',k) for k in event.all('complement')]
    for rel in links:
        if rel.get('from')==root.id and rel.get('to')==event.id and root!=event:
            continue
        if rel.get('from')!=event.id:
            return
        targets.append((rel.get('marker','').lower(),rel.get('to')))
    if len(targets)>1:
        return
    role,obj_id=targets[0] if targets else ('none',None)
    obj=graph.get(obj_id)
    noun=''
    article=''
    if obj_id:
        if not obj or obj.type!='syntax.nominal' or not obj.get('head'):
            return
        noun=obj.get('head')
        deps=[v.lower() for v in obj.all('dependent')]
        if len(deps)>2 or set(deps)-(ROLES['plain']|ROLES['attribute']):
            return
        if noun.lower() in ROLES['pronoun']:
            role='pronoun:'+noun.lower()
            noun=''
        elif (not noun.isalpha() or noun[0].isupper() or noun.lower() in
              feeling.SCOPE['pronouns']|focus.WORDS['time']|session.FORMS['pronoun']):
            return
        article=' '.join(v for v in deps if v in ROLES['plain'])
    key='|'.join([aspect,signature(event),role])
    return dict(key=key,verb=verb,noun=noun,role=role,article=article,root=root.id,
                event=event.id,owner=root.get('subject'),argument=obj_id)


def linked_question(wires,verb,noun=''):
    graph={w.id:w for w in wires}
    cs=[w for w in wires if w.type=='syntax.clause']
    if len(cs)!=1:
        return False
    c=cs[0]
    if (c.get('form')!='interrogative' or c.get('verb','').casefold()!=verb.casefold() or
            c.all('negation') or not subject(c,graph,'addressee')):
        return False
    if not noun:
        return True
    # The noun is either the direct object or the dependent of its question dimension.
    targets=set(c.all('complement'))
    targets.update(w.get('to') for w in wires if w.type=='syntax.relation' and
                   (w.get('from')==c.id or w.get('from') in c.all('complement')))
    matches=[w for w in wires if w.type=='syntax.nominal' and w.get('head','').casefold()==noun.casefold()]
    return len(matches)==1 and matches[0].id in targets


def propose(frames,a,wires):
    """Use a previously observed predicate transformation with a licensed argument."""
    if not a or a['role'].startswith('pronoun:'):
        return
    words=focus.tokens(wires)
    if words & ROLES['number'] or any(any(c.isdigit() for c in word) for word in words):
        return
    if any(m.lower() not in ROLES["incidental"] for w in wires for m in w.all("modifier")):
        return
    for frame in frames.get(a['key'],()):
        noun=a['noun']
        if noun not in frame['allowed']:
            continue
        dimension=set(frame['form'].lower().split()) & ROLES['dimension']
        if dimension & words:
            continue
        bound=noun if '{x}' in frame['form'] else ''
        return dict(a,text=frame['form'].format(x=bound,v=frame['verb']),
                    qverb=frame['verb'],bound=bound,novel=noun not in frame['seen'],
                    support=frame['support'],example=frame['example'],form=frame['form'])


def offer(vm,sentences):
    if len(sentences)!=1 or 'questions' in vm.proof['rules']:
        return
    wires=sentences[0]
    proposal=propose(vm.kb['followups'],argument(wires),wires)
    if proposal and not any(w.type=='dialog.ready' and proposal['text'] in w.get('text') for w in vm.ctxt.values()):
        return proposal


def prefer(ranked):
    for i,(act,score) in enumerate(ranked):
        if act in ROLES['replaceable'] or act.startswith('event-'):
            return ranked[:i]+[('event-bound',score)]+ranked[i:]
    return ranked


def certified(surface,proposal):
    from .. import parse
    return bool(surface and surface['output']==proposal['text'] and
                linked_question(parse(surface['sop']),proposal['qverb'],proposal['bound']))
