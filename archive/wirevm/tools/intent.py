"""Sparse, count-based evidence for the speech menu. No user or assistant text in the index."""
import hashlib
import numpy as np
from . import conversation,session


def features(sentences,*,explain=False,separate=False):
    result=set()
    for sentence in sentences:
        graph={w.id:w for w in sentence}
        nested=set()
        if separate:
            parents={w.id for w in sentence if w.type=='syntax.clause' and w.get('form')=='nonfinite'}
            nested.update(parents)
            nested.update(link for w in sentence if w.id in parents for _,link in w.refs()
                          if link in graph and graph[link].type=='syntax.nominal')
        words=[]
        for w in sentence:
            prefix='nonfinite/' if w.id in nested else ''
            for role,literal in w.strings():
                token=literal.casefold()
                result.add(prefix+'lex:'+token)
                result.add(prefix+'slot:'+role+'='+token)
                words.append(prefix+token)
            if w.type=='syntax.clause':
                verb=w.get('verb','').casefold()
                for role,link in w.refs():
                    if link in graph and graph[link].get('head'):
                        result.add(prefix+'link:'+verb+' '+role+' '+graph[link].get('head').casefold())
        result.update('pair:'+x+' '+y for x,y in zip(words,words[1:]))
    encoded={int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),'little'):s
             for s in result}
    return encoded if explain else np.array(sorted(encoded),dtype=np.uint64)


def neighbors(features,table,k):
    """Cosine over weighted binary features. Each posting list has unique document IDs."""
    vocab=table['intent_vocab']
    index=vocab.searchsorted(features).clip(max=len(vocab)-1)
    known=index[vocab[index]==features]
    if len(known)==0:
        return np.empty(0,dtype=int),np.empty(0)
    freq=table['intent_idf'][known]
    norm=np.sqrt(freq@freq+(len(features)-len(known))*float(table['intent_unseen'][0])**2)
    scores=np.zeros(len(table['intent_labels']),dtype=np.float32)
    start=table['intent_start']
    for i,value in zip(known,freq):
        scores[table['intent_rows'][start[i]:start[i+1]]]+=value*value
    scores*=table['intent_scale']/norm
    cutoff=np.partition(scores,-k)[-k]
    tied=np.flatnonzero((scores>=cutoff)&(scores>0))
    best=tied[np.argsort(-scores[tied],kind='stable')[:k]]
    return best,scores[best]


def vote(table,idx,scores):
    if not len(idx):
        return 0,0.
    mass=np.bincount(table['intent_labels'][idx],weights=scores**2)
    choice=int(mass.argmax())
    return choice,float(scores[0]*mass[choice]/mass.sum())


def observe(vm,policy):
    turn=next(iter(vm.wmem.values()))
    query=session.lookup(vm,turn)
    if query and (query['owner']=='user' or query['status']!='absent'):
        return
    if any(w.type=='dialog.entry' for w in vm.ctxt.values()):
        return
    sentences=conversation.clauses(vm.wmem,turn)
    if 'context_strength' in policy:
        from .context_tone import contrast
        if contrast(sentences[-1]):
            return
        sentences=sentences[-1:]
    encoded=features(sentences)
    idx,scores=neighbors(encoded,policy,int(policy['intent_k'][0]))
    label,score=vote(policy,idx,scores)
    if label and score>=policy['intent_threshold'][0]:
        return dict(action=str(policy['intent_names'][label]),score=score,
                    rows=policy['intent_source'][idx].tolist(),similarity=scores.tolist())


def foreground(wires):
    """Keep main predicates and their own participants. Exclude embedded reasons for an act."""
    embedded={w.get('to') for w in wires if w.type=='syntax.relation'}
    embedded.update(link for w in wires if w.type=='syntax.clause' for _,link in w.refs())
    clauses=[w for w in wires if w.type=='syntax.clause' and w.id not in embedded
             and w.get('form')!='nonfinite']
    if not clauses:
        return []
    roots={w.id for w in clauses}
    args={link for c in clauses for _,link in c.refs()}
    return [w for w in wires if w.id in roots or (w.id in args and w.type=='syntax.nominal')]


def supported(ranking,vm,policy):
    """Use the same independent evidence for the extra intent proposal and older menu choices."""
    from . import utterance
    header=next(iter(vm.wmem.values()))
    parts=conversation.clauses(vm.wmem,header)
    mode=int(policy['support_scope'][0]) if 'support_scope' in policy else 0
    clause=foreground(parts[-1]) if mode==1 else parts[-1]
    names=features([clause],explain=True,separate=mode==2)
    encoded=np.array(sorted(names),dtype=np.uint64)
    vocab=policy['support_vocab']
    at=vocab.searchsorted(encoded).clip(max=len(vocab)-1)
    at=at[vocab[at]==encoded]
    evidence={}
    for i,act in enumerate(policy['intent_names']):
        if not i:
            continue
        if act in ('bye','greet') and utterance.eligible(parts[-1],act):
            evidence[str(act)]={'structural':True}
        elif len(at):
            row=at[np.argmax(policy['support_matrix'][at,i])]
            value=policy['support_matrix'][row,i]
            if value>=policy['support_min'][0]:
                evidence[str(act)]=dict(feature=names[int(vocab[row])],score=float(value),
                                        examples=int(policy['support_inside'][row,i]),
                                        occurrences=int(policy['support_doc'][row]))
    vm.proof['intent_support']=evidence
    controlled=set(policy['intent_names'][1:])
    return [(act,score) for act,score in ranking if act not in controlled or act in evidence]
