"""A scoped affect observation backed by separate comment and response counts."""
from . import conversation,focus,utterance,feeling


def final_clause(segment):
    graph={w.id:w for w in segment}
    clauses=[w for w in segment if w.type=='syntax.clause']
    links=[w for w in segment if w.type=='syntax.coordination'
           and w.get('conjunction','').casefold() in utterance.C['contrast']]
    if links and links[-1].all('conjunct'):
        c=graph.get(links[-1].all('conjunct')[-1])
    else:
        c=clauses[0] if len(clauses)==1 else None
    return c if c and c.type=='syntax.clause' else None


def cue(segment):
    c=final_clause(segment)
    if not c or c.get('form')!='declarative':
        return None
    graph={w.id:w for w in segment}
    subj=graph.get(c.get('subject'))
    if not subj or subj.get('head','').casefold() not in feeling.SCOPE['speaker'] or subj.all('dependent'):
        return None
    if c.all('negation') or focus.tokens([c]) & feeling.SCOPE['negation']:
        return None
    if any(w.type=='syntax.relation' and w.get('to')==c.id for w in segment):
        return None
    aux={a.lower() for a in c.all('auxiliary')}
    if aux-feeling.SCOPE['linking']:
        return None
    verb=c.get('verb','').lower()
    candidates=[v.lower() for v in c.all('modifier')] if verb in feeling.SCOPE['linking'] else [verb]
    return c,[v for v in candidates if v not in feeling.SCOPE['intensity'] and v not in focus.WORDS['time']]


def assess(vm,policy):
    header=next(iter(vm.wmem.values()))
    segment=conversation.clauses(vm.wmem,header)[-1]
    result=cue(segment)
    if not result:
        return
    c,words=result
    if 'tone_map' in policy:
        hits=[w for w in words if w in policy['tone_map']]
        if len(hits)!=1:
            return
        w=hits[0]
        label,counts,rating=policy['tone_map'][w]
        return dict(clause=c.id,subject=c.get('subject'),word=w,sign=label,comments=counts,rating=rating)
    matches=[(w,policy['affect_map'][w]) for w in words if w in policy['affect_map']]
    if len(matches)!=1:
        return
    w,(label,values)=matches[0]
    return dict(clause=c.id,subject=c.get('subject'),word=w,sign=label,
                comments=values[:3],reactions=values[3:])


def supported(ranking,policy,vm):
    """An explicit speech action can require stronger evidence than mere lexical overlap."""
    classes=dict(policy['tone_families'])
    evidence=vm.proof.get('appraisal',{}).get('sign')
    for action,score in ranking:
        first=action.split(':')[1] if action.startswith('join:') else action
        if first not in classes or classes[first]==evidence:
            yield action,score
