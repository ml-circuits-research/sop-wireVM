"""Evaluate three packet orderings per scenario. No desired replies enter the policy."""
from collections import Counter
import json
from pathlib import Path
from compound import Conversation
from spec import scenarios
import panels
from wirevm import reading
from wirevm.tools import transactions as tx
from experiments.e37_planning.export import publish

HERE=Path(__file__).resolve().parent


def check(r,assignments,requests):
    ledger={}
    for i,(_,_,(owner,k,value)) in enumerate(assignments):
        ledger[owner,k]=f'u{i}.dialog.record',value
    field=assignments[0][2][1]
    emitted=r['selected']
    outputs=[]
    wrong=0
    for vm in emitted:
        row=tx.one(vm,'dialog.row')
        if row:
            key=row.get('owner'),row.get('field')
            wrong+=int(ledger.get(key)!=(row.get('origin'),row.get('content')))
        outputs.append(vm)
    exact=(len(outputs)==len(requests) and all(
        panels.valid_recall(vm,q[1],ledger[owner,field][0],owner,field)
        for vm,(owner,q) in zip(outputs,requests)))
    writes=0
    for i,vm in enumerate(r['steps']):
        w=tx.one(vm,'dialog.record')
        if w:
            writes+=int(i>=len(assignments) or
                (w.get('owner'),w.get('field'),w.get('content'))!=assignments[i][2])
    return exact,wrong,writes


def main():
    reader=reading.Readings('rvss')
    known=panels.pinned('e38/read.json')
    logic=panels.pinned('e48/test.json')
    texts=sorted({t for _,_,context,q,_ in logic for t in context+[q]})
    known.update(dict(zip(texts,reader.read(texts),strict=True)))
    # Batch all possible literal realizations for performance only.
    from wirevm import parse
    from wirevm.tools import conversation
    possible={t for s in known.values() if s for w in parse(s) if w.type=='syntax.nominal'
              for _,t in conversation.topic_variants(w)}
    possible.update(w.get('head')+'.' for s in known.values() if s for w in parse(s)
                    if w.get('head','').istitle())
    possible.update(conversation.SURFACES.values())
    possible.update(t+'.' for t in texts if t.isalpha())
    reader.read(sorted(possible),jobs=4,chunk=250)
    model=Conversation(reader=reader)
    report={}
    ledger=[]
    for split in ('test','wording','value','combination'):
        counter=Counter()
        for i,(facts,questions) in enumerate(scenarios(split,100)):
            qs=list(zip(('user','assistant'),questions,strict=True))
            orders=[(facts,qs),(facts,qs[::-1]),(facts[1::-1]+facts[2:],qs)]
            passed=[True,True]
            for n,(a,q) in enumerate(orders):
                circuits=[known[v[0]] for v in a]+[known[v[0]] for _,v in q]
                assert all(circuits)
                for j,mode in enumerate(('atomic','composition')):
                    model.bot.reset()
                    r=model.run(circuits,j==0)
                    ok,wrong,writes=check(r,a,q)
                    passed[j]&=ok
                    counter[mode+'_ok']+=int(ok)
                    counter[mode+'_wrong_source_or_value']+=wrong
                    counter[mode+'_wrong_write']+=writes
                    counter[mode+'_sequences']+=int(r['route']=='composed')
                    ledger.append((split,i,n,mode,r['route'],int(ok),wrong,writes))
            for mode,ok in zip(('atomic','composition'),passed):
                counter[mode+'_all_three']+=int(ok)
        report[split]=dict(counter)
        print(split,counter,flush=True)
    controls=Counter()
    for _,_,context,q,expected in logic:
        circuits=[known[t] for t in context+[q]]
        both=[]
        for atomic in (True,False):
            model.bot.reset()
            r=model.run(circuits,atomic)
            selected=r['selected']
            ok=len(selected)==1 and panels.valid_reason(selected[0],expected)
            both.append(bool(ok))
            controls['atomic' if atomic else 'composition']+=int(ok)
            if not atomic:
                controls['sequences']+=int(r['route']=='composed')
        controls['losses']+=int(both==[True,False])
        controls['gains']+=int(both==[False,True])
    report['logic']=dict(controls)
    print(controls,flush=True)
    report['manifest']=publish('toolVSS/composed-turns-v1',
             ['split','session','ordering','mode','route','both_exact','bad_row','bad_record'],ledger)
    (HERE/'results.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
