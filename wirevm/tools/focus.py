"""Event anchors and explicit user boundaries. These rules constrain permitted calls only."""
import csv
from .dialogue import ROOT

with (ROOT/'worlds/dialogue/limits.csv').open() as f:
    WORDS={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}
with (ROOT/'worlds/dialogue/viewpoint.csv').open() as f:
    PERSON={r['speaker']:r['listener'] for r in csv.DictReader(f)}


def tokens(wires):
    return {v.casefold() for w in wires for _,v in w.strings()}


def boundaries(sentences,prior=()):
    rules=set(prior)
    for sentence in sentences:
        words=tokens(sentence)
        if words & WORDS['avoid']:
            rules.update(k for k in ('advice','questions') if words & WORDS[k])
        elif words & WORDS['cancel']:
            rules.difference_update(k for k in ('advice','questions') if words & WORDS[k])
        if words & WORDS['listen'] and words & WORDS['hearing']:
            rules.update(('advice','questions'))
    return sorted(rules)


def event(sentence):
    graph={w.id:w for w in sentence}
    embedded={w.get('to') for w in sentence if w.type=='syntax.relation'}
    embedded.update(v for w in sentence if w.type=='syntax.clause'
                    for k,v in w.refs() if k!='subject' and v in graph and graph[v].type=='syntax.clause')
    roots=[w for w in sentence if w.type=='syntax.clause' and w.id not in embedded
           and w.get('form')=='declarative' and w.get('subject') and w.get('verb')]
    if len(roots)!=1 or any(w.get('form')=='interrogative' for w in sentence):
        return None
    c=roots[0]
    subject=graph.get(c.get('subject'))
    if not subject or subject.get('head','').lower() in WORDS['listener']:
        return None
    verbs=[v.casefold() for v in c.all('auxiliary')+[c.get('verb')]]
    words=tokens(sentence)
    if words & WORDS['avoid'] or c.all('negation') or words & WORDS['why']:
        return None
    if set(verbs) & WORDS['future']:
        tense='future'
    elif verbs[0] in WORDS['past'] or verbs[0].endswith('ed'):
        tense='past'
    else:
        tense='present'
    gaps={'why'}
    if verbs[-1] not in WORDS['state']:
        gaps.add('how')
        if tense=='past':
            gaps.add('next')
        if not words & (WORDS['time']|WORDS['when']|{'at','on','in'}) and not any(w.isdigit() for w in words):
            gaps.add('when')
        if not words & WORDS['where']:
            gaps.add('where')
    return dict(clause=c.id,subject=subject.id,predicate=verbs[-1],tense=tense,gaps=sorted(gaps))


def eligible(wires,act):
    words=tokens(wires)
    if act.startswith('self-'):
        return bool(words & WORDS['listener']) and any(w.get('form')=='interrogative' for w in wires)
    if act=='bye':
        return bool(words & WORDS['farewell'] or {'good','night'}<=words or {'take','care'}<=words
                    or {'see','you'}<=words)
    if act=='greet':
        return bool(words & WORDS['greeting'])
    return True


def licensed(act,tense,anchor):
    return bool(anchor and act.removeprefix('event-') in anchor['gaps'] and tense in ('any',anchor['tense']))


def operation(act):
    if act.startswith('self-'):
        return 'persona'
    if act.startswith(('event-','join:')):
        return 'ask-event'
    return {'bye':'farewell','greet':'greet','ack':'acknowledge','reflect':'reflect'}.get(act,'respond')
