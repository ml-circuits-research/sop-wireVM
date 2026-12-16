"""Preserve the same isolated SODA messages and group resampling by their source dialogue."""
from shared import *
from report import estimates
from collections import defaultdict
import sys


def compare(mode):
    assert DIALOGUE
    runs={}
    inputs=None
    measures={}
    for edition in (('references','backgrounds') if BACKGROUNDS else ('state','references') if REFERENCES else ('dialogue','state') if STATE else ('varied','dialogue')):
        base=WORK.parent/('reference-dialogue' if edition=='references' else edition)
        all_rows=json.loads((base/(mode+'-test.json')).read_text())
        rows=[r for r in all_rows if r['source']=='soda']
        expected=json.loads((base/(mode+'-test-report.json')).read_text())
        assert expected['manifest']==digest((HERE/edition/'dataset.json').read_text())
        identity=[(r['session'],r['turn'],r['text'],r['target']) for r in rows]
        if inputs is None:inputs=identity
        assert identity==inputs and len(rows)==1572
        distribution=Counter()
        for r in rows:
            assert r['turn']=='0' and 'tool.dialog-reply ' in r['target']
            r['i']=r['session'].rsplit(':',1)[0]
            r['metrics']={k:r['metrics'][k] for k in ('speech','unwanted','empty')}
            distribution[r['reply']]+=1
        measures[edition]=dict(distinct_nonempty=len(set(distribution)-{''}),
                               leading=distribution.most_common(5),dataset=expected['manifest'])
        runs[edition]=rows
    a,b=runs.values()
    delta=estimates(runs,list(runs),3115)
    report=dict(model=mode,isolated_turns=len(inputs),distinct_texts=len({r[2] for r in inputs}),
                reply_changed=sum(x['reply']!=y['reply'] for x,y in zip(a,b,strict=True)),
                output=measures,comparison=delta)
    (SPEC.parent/'comparison'/(mode+'-social.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(mode,delta['speech'],flush=True)


def examples(mode):
    # Local qualitative replay only. The caller supplies messages privately, never paired with future answers.
    from play import Request, Wires, Gemma
    m=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    with (WORK.parent/'dialogue'/'chat-prompts.csv').open() as f:rows=list(csv.DictReader(f))
    text=[r['text'] for r in rows]
    readings=Readings('rvss').read(text)
    out=[]
    for row,sop in zip(rows,readings,strict=True):
        if row['turn']=='0':
            s=Session.start(Canvas.initial([('Client','blue'),('API','teal'),('Cache','green')]))
            turn=0
        assert int(row['turn'])==turn
        if not sop:raise ValueError(row)
        y,=m.run([Request(s,row['text'],sop)])
        out.append(dict(**row,syntax=sop,program=y.raw or single(y.calls),response=y.response,error=y.error))
        turn+=1
        s=y.session
    (WORK/(mode+'-local-chat.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('local replay',mode,len(rows))


if __name__=='__main__':
    for m in sys.argv[2:]:
        if sys.argv[1]=='examples':examples(m)
        elif sys.argv[1]=='compare':compare(m)
        else:raise ValueError(sys.argv[1])
