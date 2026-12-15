"""Evaluate the observed sign against the complete GoEmotions test split."""
from collections import Counter
from emotions import ROOT, comments, fetch
from wirevm import parse
from wirevm.reading import Readings
from wirevm.tools.feeling import observe, observations, aggregate


def run(local=False):
    import json
    fetch()
    cases=list(comments('test'))
    reader=Readings('rvss')
    circuits=reader.read([t for _,t,_ in cases],jobs=6,chunk=160)
    reasons=Counter()
    matrix=Counter()
    for (_,_,expected),sop in zip(cases,circuits):
        res=observe(parse(sop)) if sop else dict(reason='no-syntax',sign='unknown')
        if local and sop:
            signal=aggregate(observations(parse(sop)))
            res=dict(sign=signal,reason="explicit" if signal in ("positive","negative") else signal)
        reasons[res['reason']]+=1
        matrix[res['sign']+'/'+expected]+=1
    total=sum(reasons.values())
    report=dict(total=total,issued=reasons['explicit'],matched=sum(matrix[g+'/'+g] for g in ('positive','negative')),
                reasons=reasons,observed_gold=matrix)
    print(report)
    (ROOT/('emotion-clauses.json' if local else 'emotion-test.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
    run(True)
