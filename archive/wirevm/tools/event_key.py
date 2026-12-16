"""Countable keys for event expectations. A question is still a question, never a stored fact."""
from collections import defaultdict
from functools import lru_cache
import csv,hashlib
from zipfile import ZipFile
from ..importers.wordnet import SOURCE,SHA
from .dialogue import ROOT
from .feeling import TABLE

with (ROOT/'worlds/dialogue/event-roles.csv').open() as f:
    roles={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}


@lru_cache(1)
def wordnet():
    # Keep all possible noun classes. Never resolve a polysemous noun by arbitrary iteration order.
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SHA:
        raise ValueError('unexpected WordNet release')
    classes=defaultdict(set)
    verbs=set()
    with ZipFile(SOURCE) as z:
        labels={int(n):label for n,label,_ in (line.split() for line in z.read('wordnet31/lexnames').decode().splitlines())}
        for kind in ('noun','verb'):
            for line in z.open('wordnet31/data.'+kind):
                if not line[:1].isdigit():
                    continue
                words=line.split(b'|')[0].decode().split()
                for word in words[4:4+int(words[3],16)*2:2]:
                    if kind=='noun':
                        classes[word.lower()].add(labels[int(words[1])])
                    else:
                        verbs.add(word.lower())
        exceptions={line.split()[0]:line.split()[1] for line in z.read('wordnet31/verb.exc').decode().splitlines()}
    return {k:tuple(sorted(v)) for k,v in classes.items()},verbs,exceptions


@lru_cache(100000)
def lemma(word):
    if word in roles['copula']:
        return 'be'
    _,verbs,exceptions=wordnet()
    if word in exceptions:
        return exceptions[word]
    if word in verbs:
        return word
    for suffix,replacement in [('ies','y'),('es',''),('s',''),('ed','e'),('ed',''),('ing','e'),('ing','')]:
        if word.endswith(suffix):
            stem=word[:-len(suffix)]+replacement
            if stem in verbs:
                return stem
            if len(stem)>2 and stem[-1]==stem[-2] and stem[:-1] in verbs:
                return stem[:-1]
    return word


def nominal(w):
    if w is None or w.type!='syntax.nominal' or not w.get('head'):
        return ''
    head=w.get('head').casefold()
    for role in ('speaker','listener'):
        if head in roles[role]:
            return role
    return head


def keys(wires):
    graph={w.id:w for w in wires}
    words={v.casefold() for w in wires for _,v in w.strings()}
    negative=bool(roles['negative']&words)
    signs={TABLE[w]['sign'] for w in words if w in TABLE}
    levels={}
    if len(signs)==1 and not negative:
        levels['affect']=(next(iter(signs)),)
    subordinate={w.get('to') for w in wires if w.type=='syntax.relation'}
    subordinate.update(v for w in wires if w.type=='syntax.clause' for k,v in w.refs()
                       if v in graph and k!='subject' and graph[v].type=='syntax.clause')
    roots=[w for w in wires if w.type=='syntax.clause' and w.get('form') in roles['finite']
           and w.get('verb') and w.id not in subordinate]
    if len(roots)!=1:
        return levels
    c=roots[0]
    verb=lemma(c.get('verb').casefold())
    actor=nominal(graph.get(c.get('subject')))
    objects=tuple(n for i in c.all('complement') if (n:=nominal(graph.get(i))))
    agents=[w.get('to') for w in wires if w.type=='syntax.relation' and w.get('from')==c.id
            and w.get('marker','').lower() in roles['agent']]
    if len(agents)==1 and roles['copula'] & {a.lower() for a in c.all('auxiliary')} and not objects:
        actor,objects=nominal(graph.get(agents[0])),(actor,)
    # Even the bare verb level keeps force and polarity. A bare copula has no event content.
    predicative=tuple(m.lower() for m in c.all('modifier')) if verb=='be' else ()
    if verb=='be' and not objects and not predicative:
        return levels
    base=(c.get('form'),negative,verb)
    levels['verb']=base
    if objects:
        categories=tuple(wordnet()[0].get(obj,()) for obj in objects)
        if all(categories):
            levels['class']=base+(categories,)
    if actor and (objects or predicative or not c.all('complement')):
        levels['exact']=base+(actor,objects,predicative)
    return levels
