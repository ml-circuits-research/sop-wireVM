"""Separate a rejected reading from a missing independent argument on the first blocked edit."""
from collections import Counter
import json
from scenarios import HERE
from wording_data import message_set,reserved,pattern,additional,test,DEST
from wording_fit import paths,source
from wirevm.tools.drawing import words


def audit():
    original,_=source('original')
    tasks,inputs=additional()
    training=original+tasks
    held=test()
    def families(cases):
        return {pattern(s[k],t) for t in cases for s in t.turns for k in ('text','reply') if k in s}
    leakage=dict(exact_overlap=len(message_set(training)&message_set(held)),
                 pattern_overlap=len(families(training)&families(held)),
                 reserved_verbs=sum(reserved(text) for text in message_set(training)))
    missing=Counter()
    rejection=Counter()
    for task,_,why in paths('varied'):
        if why is None:
            continue
        step=task.turns[why]
        sop=inputs[step['text']]
        op=step['change'][0]
        if not sop or ('reply' in step and not inputs[step['reply']]):
            rejection[op]+=1
        else:
            standalone={x.casefold() for _,_,x in words(sop)}
            if any(x.casefold() not in standalone for x in step['change'][1:]):
                missing[op]+=1
    out=dict(split=leakage,missing_input=rejection,missing_literal=missing,
             original=json.loads((DEST/'original-coverage.json').read_text()),
             varied=json.loads((DEST/'varied-coverage.json').read_text()),
             client=json.loads((DEST/'generation.json').read_text()))
    print(leakage,rejection,missing)
    (HERE/'wording-audit.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':
    audit()
