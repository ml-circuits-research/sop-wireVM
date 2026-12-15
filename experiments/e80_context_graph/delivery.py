"""A complete conversation at a time, in explicit document mode. No prediction file at runtime."""
from collections import Counter
import io,json,os,sys
from pathlib import Path

from data_coqa import HERE,rows,digest
from evaluate_map import score,restore,read,render
from memory_data import inputs
from wirevm.toolvss import ToolChat
from wirevm.tools.passages import DocumentSession
from experiments.e37_planning.export import publish


def parent():
    b=Path(os.environ['DOCUMENT_PARENT']).read_bytes()
    assert digest(b)==json.loads((HERE.parent/'e73_grounding/training.json').read_text())['archive']['sha']
    return ToolChat(io.BytesIO(b))


def main():
    ds=rows('validation')
    selected=sorted(range(len(ds)),key=lambda i:digest(f'delivery80:{i}'.encode()))[:20]
    net=restore('structure')
    model=parent()
    # Warm the reader on the union of unverified proposal strings. This only
    # populates its exact text cache. No strings or labels enter DocumentSession.
    pred=read('structure')
    expected={}
    for i in selected:
        row=ds[i]
        _,spans,_=inputs(row['story'],[])
        for j,p in enumerate(pred[i]):
            if p[0]==0:
                expected[i,j]=render(row['story'],spans,p)+'.'
    model.reader.read(list(expected.values()),jobs=5,chunk=65)
    ledger=[]
    for i in selected:
        row=ds[i]
        s=DocumentSession(model,net,row['story'])
        for j,q in enumerate(row['questions']):
            result=s.ask(q)
            t=result['text']
            loc=result['source']
            status=result.get('reason','delivered')
            proposed=expected.get((i,j),'')
            inside=-1
            if t:
                assert t==proposed==row['story'][loc['start']:loc['end']]+'.'
                assert loc['sha256']==digest(row['story'].encode())
                assert [c.type for c in s.calls]==['tool.consult','tool.remind','tool.say','tool.halt']
                assert result['circuits']
                inside=int(row['answers']['answer_start'][j]<=loc['start'] and loc['end']<=row['answers']['answer_end'][j])
            gold=row['answers']['input_text'][j]
            f,x=score(t,gold)
            ledger.append((i,j,status,round(score(proposed,gold)[0],8),round(f,8),x,inside))
    stats=dict(panel=selected,turns=len(ledger),proposed=len(expected),status=dict(Counter(r[2] for r in ledger)),
               proposal_f1=sum(r[3] for r in ledger)/len(ledger),delivery_f1=sum(r[4] for r in ledger)/len(ledger),
               exact=sum(r[5] for r in ledger),inside=sum(r[-1]==1 for r in ledger),
               unsupported_by_reference=sum(r[2]=='delivered' and not r[4] for r in ledger))
    stats['manifest']=publish('toolVSS/evidence-delivery-v1',
            ['doc','turn','status','proposal_f1','delivered_f1','exact','in_support'],ledger)
    (HERE/'delivery.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats)


if __name__=='__main__':
    main()
