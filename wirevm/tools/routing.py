"""Frequency evidence for a learned tool choice. No reference word or source task ID enters a feature."""
import re,zlib
import numpy as np
from . import session,focus,utterance,conversation,moves

SIZE=262144


def bucket(label):
    return zlib.crc32(label.encode())%SIZE


def evidence(vm,previous=None):
    header=next(iter(vm.wmem.values()))
    chunks=conversation.clauses(vm.wmem,header)
    last=chunks[-1]
    words=[(k,v.casefold()) for part in chunks for w in part for k,v in w.strings()]
    labels=set()
    states=set()
    current=focus.tokens(last)
    query=session.lookup(vm,header)
    if query:
        states.add('record:'+query['status'])
        labels.add('owner:'+query['owner'])
        if query.get('unresolved'):
            states.add('unanswered-field')
    if 'choice_resolver' in vm.kb:
        from . import open_turn
        entries={k:v for k,v in vm.ctxt.items() if v.type=='dialog.entry'}
        if entries and open_turn.resolve(vm,header,entries):
            states.add('attached')
    elif any(w.type=='dialog.entry' for w in vm.ctxt.values()) and current&set(vm.kb['fields']):
        states.add('attached')
    if session.claim(last,header):
        states.add('claim')
    for a in ('greet','bye'):
        if utterance.eligible(last,a):
            states.add('social:'+a)
    for bound in focus.boundaries(chunks):
        states.add('limit:'+bound)
    if previous is None:
        prev=next((w for w in vm.wmem.values() if w.type=='dialog.turn' and w.get('speaker')=='assistant'),None)
        previous=' '.join(moves.lexical(conversation.members(vm,prev))) if prev else ''
    labels.update('prev:'+v for v in moves.WORDS.findall(previous.lower())[-12:])
    for i,(k,v) in enumerate(words):
        labels.add('word:'+v)
        labels.add('role:'+k+'='+v)
        if i:
            labels.add('pair:'+words[i-1][1]+' '+v)
    for c in last:
        if c.type=='syntax.clause':
            labels.add('form:'+c.get('form',''))
            labels.add('construction:'+c.get('form','')+'/'+'/'.join(k for k,v in c.refs()))
    sign=utterance.affect(last)
    if sign!='unknown':
        labels.add('sign:'+sign)
    event=vm.event(last)
    if event:
        labels.add('tense:'+event['tense'])
        labels.update('gap:'+g for g in event['gaps'])
    labels.update(states)
    ids=sorted({bucket(t) for t in labels})
    context=bucket('|'.join(sorted(states))) if states else -1
    return ids,context


def rank(policy,vm):
    ids,key=evidence(vm)
    vocab=policy['vocab']
    at=np.searchsorted(vocab,ids).clip(max=len(vocab)-1)
    at=at[vocab[at]==ids]
    logits=policy['bias']+policy['weights'][at].sum(axis=0,dtype=np.float32)*policy['scales']
    # A unanimous training conditional is directly auditable. Other cases use the feature likelihoods.
    if key>=0:
        p=int(np.searchsorted(policy['contexts'],key))
        if p<len(policy['contexts']) and policy['contexts'][p]==key:
            row=policy['votes'][p]
            if row.sum()>=3 and np.count_nonzero(row)==1:
                logits[row.argmax()]=logits.max()+1
    if 'reaction_vocab' in policy and key<0:
        vm.proof['reaction_open']=True
    if 'affect_map' in policy and key<0:
        from . import appraisal
        if 'context_strength' in policy:
            from . import context_tone
            cue=context_tone.assess(vm,policy)
        else:
            cue=appraisal.assess(vm,policy)
        if cue:
            vm.proof['appraisal']=cue
            pick=dict(policy['affect_actions']).get(cue['sign'])
            if pick and 'tone_prefer' in policy:
                compatible={k for k,sign in policy['tone_families'] if sign==cue['sign']}
                choices=[i for i,name in enumerate(policy['names']) if name in compatible]
                if choices:
                    winner=max(choices,key=lambda i:logits[i])
                    cue['default']=pick
                    pick=str(policy['names'][winner])
                    cue['preferred']=pick
            if pick:
                logits[policy['names']==pick]=logits.max()+1
    if 'intent' in vm.proof:
        logits[policy['names']==vm.proof['intent']['action']]=logits.max()+1
    return [(str(policy['names'][i]),float(logits[i])) for i in np.argsort(-logits)]
