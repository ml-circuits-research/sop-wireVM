"""Evidence for a possible follow-up. The offline response and next turn never enter the runtime."""
import csv,re
from . import focus,dialogue,utterance,session,feeling

with (dialogue.ROOT/'worlds/dialogue/event-questions.csv').open() as f:
    C={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}
TOKEN=re.compile(r"[a-z]+(?:'[a-z]+)?")
SKIP=feeling.SCOPE['pronouns']|C['grammatical']|C['private']|feeling.SCOPE['intensity']|focus.WORDS['time']


def question(text,wires):
    """Derive content obligations and the requested detail from a corpus interrogative."""
    terms=TOKEN.findall(text.casefold())
    if not terms or terms[0] not in C['wh'] or not text.endswith('?') or len(terms)>9:
        return
    words=focus.tokens(wires)
    cs=[w for w in wires if w.type=='syntax.clause']
    if len(cs)!=1 or cs[0].get('form')!='interrogative' or cs[0].all('negation'):
        return
    if words & (C['private']|feeling.SCOPE['negation']) or any(w.type=='syntax.coordination' for w in wires):
        return
    if not words & (C['subject']|C['neutral']) or not cs[0].get('verb'):
        return
    need=words-C['grammatical']-C['request']-C['dimension']-C['elicit']
    if len(need)>1 or any(not x.isalpha() for x in need):
        return
    first=terms[0].split("'")[0]
    gap=first
    for key in ['amount','duration','kind','feeling']:
        if words & C[key]:
            gap=key
            break
    if gap=='how' and words&C['progress']:
        gap='progress'
    return dict(gap=gap,need=sorted(need),addresses=bool(words&C['subject']))


def event(wires):
    """Describe the principal assertion and preserve the wire of each piece of evidence."""
    if focus.tokens(wires)&(session.FORMS['uncertain']|feeling.SCOPE['negation']):
        return
    anchor=utterance.event(wires)
    if not anchor:
        return
    graph={w.id:w for w in wires}
    clause=graph[anchor['clause']]
    actor=graph.get(clause.get('subject'))
    if not actor:
        return
    who=actor.get('head','').casefold()
    person='speaker' if who in feeling.SCOPE['speaker'] else 'neutral' if who in C['neutral'] else 'other'
    predicate=anchor['predicate']
    tense=anchor['tense']
    key=person+'|'+tense+'|'+predicate
    ids={clause.id,*clause.all('complement')}
    for link in wires:
        if link.type=='syntax.relation' and link.get('from')==clause.id:
            ids.add(link.get('to'))
    content={}
    for wid in sorted(i for i in ids if i):
        w=graph.get(wid)
        if w:
            for k,v in w.strings():
                token=v.casefold()
                if k in ('modifier','head','verb') and token.isalpha() and token not in SKIP and token!=predicate:
                    content[token]=(k,wid)
    features={}
    if predicate not in SKIP|feeling.SCOPE['linking']:
        features[key]=[clause.id]
    for word,(k,wid) in content.items():
        features[key+'|'+k+'|'+word]=[clause.id,wid]
        features[person+'|'+tense+'|*|'+k+'|'+word]=[clause.id,wid]
    if not features:
        return
    return dict(features=features,clause=clause.id,actor=actor.id,person=person,
                content=sorted({predicate,*content}),gaps=anchor['gaps'])


def licensed(form,e,words):
    if form['addresses'] and e['person']!='speaker':
        return False
    if not set(form['need'])<=set(e['content']):
        return False
    gap=form['gap']
    if gap in ('where','when') and gap not in e['gaps']:
        return False
    if gap in ('when','duration','amount') and (words & (focus.WORDS['time']|C['elapsed']) or
                any(any(c.isdigit() for c in w) for w in words)):
        return False
    if gap=='amount' and words&C['quantity']:
        return False
    if gap in ('how','progress') and words&C['progress_value']:
        return False
    if gap=='feeling' and words&C['feeling']:
        return False
    return True


def detail(sentences):
    """An explicit referent in an assertion can fill the thing being asked about."""
    given=set()
    words=set()
    stated=False
    for part in sentences:
        words.update(focus.tokens(part))
        actors={w.get('subject') for w in part if w.type=='syntax.clause'}
        for w in part:
            if w.type!='syntax.nominal' or w.id in actors:
                continue
            noun=w.get('head','').casefold()
            if noun in C['indefinite']:
                stated=True
            elif noun and noun not in SKIP and noun not in focus.WORDS['time']|C['interval']:
                given.add(noun)
    return dict(words=words,given=given,missing=stated and not given)


def gap_open(form,ev,state):
    words=state['words']
    if not licensed(form,ev,words):
        return False
    if form['gap']=='duration' and words & (C['interval']|C['digit']|focus.WORDS['when']):
        return False
    if form['gap']=='where' and words&focus.WORDS['where']:
        return False
    if form['gap']=='when' and words&(C['interval']|focus.WORDS['when']):
        return False
    if form['gap']=='identity' and not state['missing']:
        return False
    if form['gap']=='object' and state['given']:
        return False
    if form['gap']=='kind' and not state['given']:
        return False
    if form['gap']=='who' and words&focus.WORDS['listener']:
        return False
    return True


def refine(form,wires):
    """Mark unqualified requests for a referent or an object already disclosed."""
    words=focus.tokens(wires)
    info=dict(form)
    if form['gap']=='what':
        if words<=C['request']|C['neutral']|feeling.SCOPE['linking']:
            info['gap']='identity'
        elif not words&C['neutral'] and not words&C['dimension'] and not form['need']:
            info['gap']='object'
        elif form['need'] and not words&C['neutral'] and any(w.get('verb','').lower() in form['need'] for w in wires):
            info['gap']='object'
    return info


def suggest(table,sentences,state,recent=()):
    if any(w.get('form') in ('interrogative','imperative') for part in sentences for w in part):
        return
    ev=event(sentences[-1])
    if not ev:
        return
    options=[]
    structural='roles' in table or 'pooled' in table
    if structural:
        from . import argument_roles
        shape=argument_roles.structure(sentences[-1],ev['clause'])
    for feature,ids in ev['features'].items():
        for row in table['events'].get(feature,()):
            q=row['question']
            if any(q in t for t in recent):
                continue
            form=table['forms'][q]
            if not gap_open(form,ev,state):
                continue
            evidence={}
            if structural:
                roles=table['pooled'] if 'pooled' in table else table['roles'].get(feature,{})
                n=roles.get(q,{}).get(shape,0)
                if not n or not argument_roles.compatible(form,sentences[-1]):
                    continue
                evidence=dict(structure=shape,matching_contexts=n)
            options.append(dict(row,feature=feature,source=ids,actor=ev['actor'],event=ev['clause'],
                                gap=form['gap'],**evidence))
    if options:
        return max(options,key=lambda p:(p['score'],p['contexts'],p['feature'],p['question']))


def listen(vm,sentences):
    if 'questions' in vm.proof['rules']:
        return
    state=detail(sentences)
    filled=[]
    if state['given'] and not state['missing']:
        filled.append('reveal')
    if state['words'] & C['progress_value'] and state['words']&C['progress']:
        filled.append('event-how')
    anchor=vm.proof['anchor']
    graph=vm.wmem
    if anchor and anchor['predicate'] in feeling.SCOPE['linking']:
        clause=graph[anchor['clause']]
        if any(graph[k].type=='syntax.nominal' and graph[k].get('head','').casefold() in state['given']
               and set(a.casefold() for a in graph[k].all('dependent')) & session.FORMS['possessor']
               for k in clause.all('complement')):
            filled.append('event-why')
    if filled and vm.kb['event_questions']['suppress']:
        vm.proof['filled']=filled
    recent=[w.get('text') for w in vm.ctxt.values() if w.type=='dialog.ready']
    return suggest(vm.kb['event_questions'],sentences,state,recent)


def rank(ranked,vm):
    blocked=vm.proof.get('filled',())
    added=False
    for act,score in ranked:
        if (not added and 'event-evidence' in vm.proof['options'] and
                (act in C['replaceable'] or act.startswith('event-'))):
            yield 'event-evidence',score
            added=True
        if act.split(':')[-1] not in blocked:
            yield act,score
