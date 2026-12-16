"""Run the same held-out requests from the policy's own state and from independently verified state."""
from collections import Counter,defaultdict
import json,sys
from compare import (SPEC,WORK,REFERENCES,episodes,restore,replay,Gemma,Wires,Request,
                     fingerprint,specification,record,digest)


def summarize(mode):
    source=WORK/(mode+'-test.json')
    report=json.loads((WORK/(mode+'-test-report.json')).read_text())
    assert report['manifest']==fingerprint()
    actual={(r['session'],int(r['turn'])):r for r in json.loads(source.read_text())
            if r['source'].startswith('talk-reference-')}
    assert len(actual)==specification()['references']['test.turns']
    cases=[]
    for ep in episodes(('test',)):
        if not ep[0]['source'].startswith('talk-reference-'):continue
        s=restore(ep[0]['state'])
        for r in ep:
            after,_=replay(s,r)
            if any(kind in r['calls'] for kind in ('tool.dialog-resolve ','tool.dialog-pick ')):
                key=(r['session'],int(r['turn']))
                assert (r['text'],r['calls'])==(actual[key]['text'],actual[key]['target'])
                cases.append((r,s,after,actual[key]))
            s=after
    assert len(cases)==1440
    policy=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    counts=defaultdict(Counter)
    groups=defaultdict(lambda:defaultdict(list))
    examples={}
    def correct(row):
        m=row['metrics']
        if 'write_correct' in m:return m['write_correct']
        # A participant can also be read directly via its public reference.
        if row['source']=='talk-reference-speaker':return m['grounded']
        return m.get('resolve_grounded',m.get('pick_grounded',False))
    for pos in range(0,len(cases),48):
        batch=cases[pos:pos+48]
        responses=policy.run([Request(s,r['text'],r['syntax']) for r,s,_,_ in batch])
        for (r,s,after,free),y in zip(batch,responses,strict=True):
            clean=record(0,s,s,after,y,r)
            a,b=correct(free),correct(clean)
            field='answer' if 'answered' in free['metrics'] else 'write'
            op='choice' if 'tool.dialog-pick ' in r['calls'] else 'pronoun'
            family=r['source'].removeprefix('talk-reference-')
            for key in ('all',op,op+'-'+field,'family-'+family):
                c=counts[key]
                c.update(n=1,own_state=int(a),verified_state=int(b),fixed_by_state=int(b and not a),
                         lost_with_verified_state=int(a and not b),failed_in_both=int(not a and not b),
                         called_expected_tool=int(free['metrics'].get('resolve_called',free['metrics'].get('pick_called'))))
            if field=='answer' and op=='pronoun':
                groups[r['text']][r['response']].append((a,b))
            label='both-correct' if a and b else 'only-own-correct' if a else 'only-verified-correct' if b else 'both-failed'
            examples.setdefault(family+'-'+label,dict(session=r['session'],turn=r['turn'],question=r['text'],
                expected=r['response'],own=free['reply'],verified=clean['reply'],
                own_calls=free['program'],verified_calls=clean['program']))
    # One paired outcome per distinct question. Different expected replies, identical surface.
    contrasts=[]
    for text,by_response in sorted(groups.items()):
        if len(by_response)<2:continue
        values=sorted(by_response,key=lambda v:digest(text+v))[:2]
        results=[by_response[v][0] for v in values]
        contrasts.append(dict(question=text,expected=values,own=all(a for a,_ in results),
                              verified=all(b for _,b in results)))
    out=dict(model=mode,dataset=fingerprint(),counts=counts,
             contrast=dict(questions=len(contrasts),both_own=sum(p['own'] for p in contrasts),
                           both_verified=sum(p['verified'] for p in contrasts)),pairs=contrasts,examples=examples)
    (SPEC.parent/'comparison'/(mode+'-diagnosis.json')).write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    print(mode,counts['all'],out['contrast'],flush=True)


if __name__=='__main__':
    assert REFERENCES
    for mode in sys.argv[1:]:summarize(mode)
