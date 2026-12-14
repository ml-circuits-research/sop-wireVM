"""Diagnose training targets. Exact lexical recurrence is neither required nor sufficient for good dialogue."""
from collections import Counter
from hashlib import sha256
import json,sys
from questions import practice,root,social,base,write,norm
from wirevm.sop import parse

def keys(t):
    return {v for line in t['circuits'] for w in parse(line) for _,v in w.strings()}
def counts(dialogues,vocab):
    excluded={w.casefold() for w in sorted(vocab,key=vocab.get,reverse=True)[:250]}
    stats=Counter()
    for ts in dialogues:
        earlier=set()
        for t in ts:
            if t['role']=='user':
                recent=keys(t)
                continue
            tokens=keys(t)
            rare={v for v in tokens if v.isalpha() and v.casefold() not in excluded}
            stats['turns']+=1
            stats['kept_current_literal']+=int(bool(recent&rare))
            stats['kept_earlier_literal']+=int(bool((earlier-recent)&rare))
            stats['current_copy_eligible']+=int(any(vocab.get(t,0)<75 for t in recent&rare))
            earlier.update(recent)
    return dict(stats)
if __name__=='__main__':
    vocab=json.loads((base.parent/'models/e16/current/vocab.json').read_text())
    selected=base/'selected.jsonl'
    assert sha256(selected.read_bytes()).hexdigest()==json.loads((root.parent/'e16_transfer/selection.json').read_text())['sha256']
    result={}
    with selected.open() as f:result['soda']=counts((json.loads(line)[-2:] for line in f),vocab)
    for name in social:
        result[name]=counts((ts for uid,ts in practice(name)),vocab)
        print(name,result[name],flush=True)
    for label,names in [('social',[n for n in social if n not in ('paired-recall','practice-values')]),('all',social)]:
        result[label]={k:sum(result[n][k] for n in names) for k in result[names[0]]}
    write(root/'overlap.json',result)
