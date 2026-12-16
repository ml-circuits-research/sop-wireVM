"""Word evidence for a response sign. Never write an observation to the user's facts."""
from . import appraisal,conversation,feeling,focus,session,utterance


def contrast(wires):
    return any(w.get('conjunction','').casefold() in utterance.C['contrast']
               or {s.casefold() for s in w.all('discourse')} & utterance.C['contrast'] for w in wires)


def words(wires):
    return {word.casefold() for w in wires for _,word in w.strings()
            if len(word)>=3 and word.isalpha()}


def allowed(wires):
    tokens=focus.tokens(wires)
    if tokens & (feeling.SCOPE['negation'] | session.FORMS['uncertain']):
        return False
    if any(w.all('negation') or w.get('form') in ('imperative','interrogative') for w in wires):
        return False
    graph={w.id:w for w in wires}
    for w in wires:
        if w.type!='syntax.clause':
            continue
        actor=graph.get(w.get('subject'))
        if not actor:
            continue
        subject=actor.get('head','').casefold()
        linking={v.casefold() for v in w.all('auxiliary')+w.all('verb')} & feeling.SCOPE['linking']
        if linking and subject not in feeling.SCOPE['speaker'] and (
                subject in feeling.SCOPE['pronouns'] or actor.all('dependent')):
            return False
    return True


def observations(sentences):
    """Return eligible terms and their source. A final contrast cuts off earlier evidence."""
    out={}
    for i,segment in enumerate(sentences):
        late=contrast(segment)
        if late:
            out.clear()
        # First-person predicates can carry modifiers and auxiliaries. When a contrast
        # is present only the rightmost coordinated predicate can own a direct cue.
        cue=appraisal.cue(segment)
        if late:
            if cue:
                clause,items=cue
                for word in items:
                    out[word]=(i,clause.id,True)
            continue
        if not allowed(segment):
            if i==len(sentences)-1:
                out.clear()
            continue
        for word in words(segment):
            out[word]=(i,None,False)
        if cue:
            clause,items=cue
            for word in items:
                out[word]=(i,clause.id,True)
    return out


def predict(terms,lookup):
    """Keep the strongest supported polarity. Conflicting evidence is inconclusive."""
    selected=[(word,v,lookup[word]) for word,v in terms.items() if word in lookup]
    direct=[item for item in selected if item[1][2]]
    if direct:
        selected=direct
    if not selected:
        return
    if len({score>0 for _,_,score in selected})>1:
        return
    word,(sentence,clause,explicit),value=max(selected,key=lambda entry:(abs(entry[2]),entry[1][0],entry[0]))
    return dict(word=word,sign='positive' if value>0 else 'negative',strength=abs(value),
                sentence=sentence,clause=clause,direct=explicit)


def assess(vm,policy):
    header=next(iter(vm.wmem.values()))
    seen=observations(conversation.clauses(vm.wmem,header))
    cue=predict(seen,policy['context_map'])
    if cue:
        i=int(policy['context_words'].searchsorted(cue['word']))
        cue.update(comments=policy['context_counts'][i].tolist(),rating=int(policy['context_rating'][i])/10)
    return cue
