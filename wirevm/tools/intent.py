"""Sparse, count-based evidence for the speech menu. No user or assistant text in the index."""
import hashlib
import numpy as np
from . import conversation,session


def features(sentences):
    result=set()
    for sentence in sentences:
        graph={w.id:w for w in sentence}
        words=[]
        for w in sentence:
            for role,literal in w.strings():
                token=literal.casefold()
                result.add('lex:'+token)
                result.add('slot:'+role+'='+token)
                words.append(token)
            if w.type=='syntax.clause':
                verb=w.get('verb','').casefold()
                for role,link in w.refs():
                    if link in graph and graph[link].get('head'):
                        result.add('link:'+verb+' '+role+' '+graph[link].get('head').casefold())
        result.update('pair:'+x+' '+y for x,y in zip(words,words[1:]))
    return np.array(sorted(int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),'little')
                           for s in result),dtype=np.uint64)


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
