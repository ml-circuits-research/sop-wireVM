"""Verify what reached the user and count redundant fields even inside mixed requests."""
from collections import Counter
import json
import pickle
from episodes import WORK, HERE, record
from outcome import execute
from wirevm.tools.answer_card import present,ask_text

WRONG={'method','premature','binding','unsupported','empty','constraint'}


def deliver(tables,r):
    last=r['track'][-1]
    if not last['op'] or r['verdict']=='blocked':
        return 'I’m sorry, I couldn’t complete that search.',False
    name,args=last['op']
    table=tables[name[0]]
    receipt=execute(table,r["session"],name,tuple(sorted(args.items())))
    d=present(table,receipt)
    if not d.source:
        return d.text,False
    row=table.rows[name][d.source]
    assert any(s.partition('@')[0]==r['session'] for s in table.sources[d.source])
    assert d.source==last['source'] and d.source in receipt.rows and d.source in table.sources
    visible=dict(line.split(' · ',1) for line in d.text.splitlines())
    assert len(visible)==len(d.fields)
    assert all(visible[k.replace('_',' ').capitalize()]==v==row[k] for k,v in d.fields)
    return d.text,bool(d.fields)


def measure(e,arm,r,prior,tables):
    rows=r['track']
    label=r['verdict']
    report,shown=deliver(tables,r)
    printed={line.split(' · ',1)[0] for line in report.splitlines() if ' · ' in line}
    requested={k.replace('_',' ').capitalize() for k in e.requested}
    success=label=='result' and shown and requested<=printed
    extra=sum(t['other'] for t in rows)
    repeated=sum(t['repeat'] for t in rows)
    joint=[(a,b) for a,b in zip(prior,prior[1:])]
    pairs=controls=paired=holding=0
    for i,(a,b) in enumerate(joint):
        if set(e.required)<=e.visible(i).keys():
            continue
        if set(e.required)<=e.visible(i+1).keys():
            pairs+=1
            paired+=int(a=='ask' and b=='result')
        else:
            controls+=1
            holding+=int(a=='ask' and b=='ask')
    return dict(success=int(success),clean=int(success and not repeated and not extra),
                wrong=int(label in WRONG),wrong_shown=int(shown and not success),
                questions=len(rows)-1,repeats=repeated,repeated=int(repeated>0),
                unrelated=extra,stop=int(label=='stop'),limit=int(label=='budget'),
                blocked=int(label=='blocked'),synth=int(any(t['feedback']=='short' for t in rows)),
                pairs=pairs,paired=paired,controls=controls,holding=holding,
                calls=int(bool(rows[-1]['op'])),complete=int(set(e.required)<=e.visible(0).keys()),
                direct=int(success and len(rows)==1))


def read(split,extra=False):
    _,tables,es,_=record(split)
    with (WORK/(split+('-contracts.pkl' if extra else '-dialogues.pkl'))).open('rb') as f:
        traces,noise=pickle.load(f)
    scored=[]
    for e,(uid,results,prior) in zip(es,traces,strict=True):
        assert uid==e.uid
        scored.append((e,{k:measure(e,k,r,prior[k],tables) for k,r in results.items()},results))
    return tables,scored,noise


def counts(rows,arm):
    return dict(n=len(rows),**{k:sum(m[arm][k] for e,m,t in rows)
                               for k in rows[0][1][arm]})


def choose():
    _,rows,_=read('dev')
    data={arm:counts(rows,arm) for arm in rows[0][1]}
    for arm,x in data.items():
        print(arm,*[f'{k}={x[k]}' for k in ('clean','success','wrong','repeated','paired')])
    valid=[a for a,r in data.items() if isinstance(a,float) and r['wrong']<=data['current']['wrong']]
    if not valid:
        raise RuntimeError('no threshold satisfied the development error budget')
    best=max(valid,key=lambda a:(data[a]['clean'],-data[a]['wrong'],a))
    weights=json.loads((HERE/'fit.json').read_text())['sha256']
    (HERE/'selection.json').write_text(json.dumps(dict(weights=weights,threshold=best,dev=data),indent=2)+'\n')
    print('selected',best)


if __name__=='__main__':
    choose()
