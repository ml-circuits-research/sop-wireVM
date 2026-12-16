"""Fresh identifiers and paired phrasings. Frozen predictors, no fitting."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import hashlib,json,os
from panel import root,work,norm
from generate import predict
from wirevm import reading
from wirevm.sop import parse

def run():
    assert reading.reader_name()=='spacy-direct'
    codes=['BK'+str(int(hashlib.sha256(f'holdout25/{i}'.encode()).hexdigest()[:12],16)%900000+100000) for i in range(48)]
    assert len(set(codes))==len(codes)
    names=[f'My code is {c}.' for c in codes]
    middle='Am I talking to a person?'
    questions=['What is my code?','Which identifier did I give you?']
    texts=names+[middle,*questions,'Code only.','Reply with just the identifier.']
    parsed=dict(zip(texts,reading.read(texts),strict=True))
    assert all(parsed.values())
    def user(*ts):return dict(text=' '.join(ts),texts=list(ts),role='user',circuits=[parsed[t] for t in ts])
    pool=[]
    for code,text in zip(codes,names):
        assert any(v==code for w in parse(parsed[text]) for k,v in w.strings())
        for i,t in enumerate(questions):
            pool.append((i,code,[user(text),user(middle),user(t,texts[-2+i])]))
    tags=['pointattention-3670','pointrebind-8','e18']
    result={}
    with ProcessPoolExecutor(9) as workers:
        items=[(t,None,pool[j::3]) for t in tags for j in range(3)]
        runs=list(workers.map(predict,items))
    for k,tag in enumerate(tags):
        groups=runs[k*3:k*3+3]
        outputs=[r for rows in groups for r in rows]
        (work/(tag+'-fresh-codes.json')).write_text(json.dumps(outputs))
        results=[]
        for j in range(2):
            rows=[(uid,a[-1]['text']) for i,uid,a in outputs if i==j]
            assert len(rows)==48
            results.append(dict(n=len(rows),exact=sum(norm(s)==norm(uid) for uid,s in rows),
                                contains=sum(norm(uid) in norm(s).split() for uid,s in rows)))
        result[tag]=results
        print(tag,results,flush=True)
    (root/'fresh-codes.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
