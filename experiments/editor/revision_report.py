"""Save small aggregates only. All model decisions come from compare.py free runs."""
from shared import *
from wirevm.sop import SopError


def stats(rows):
    counter=Counter()
    for r in rows:
        counter['total']+=1
        for k,v in r['metrics'].items():
            if k in ('success','board','unwanted','refusal'):
                counter[k]+=int(v)
                counter[k+'_denominator']+=1
    return dict(counter)


def results(mode):
    rows=json.loads((WORK/(mode+'-test.json')).read_text())
    original=[r for r in rows if not r['source'].startswith('studio-')]
    new=[r for r in rows if r['source'].startswith('studio-')]
    layout=lambda r:'tool.draw-layout ' in r['target']
    dialog=[r for r in new if r['source']=='studio-sessions']
    by_turn={}
    for i in range(6):
        subset=[r for r in dialog if int(r['turn'])==i]
        by_turn[i]=dict(**stats(subset),exact_program=sum(r['program']==r['target'] for r in subset))
    def assignment(code):
        return {w.get('owner'):w.get('name') for w in parse(code) if w.type=='tool.dialog-name'}
    def exchanged(r):
        expected=assignment(r['target'])
        try:
            actual=assignment(r['program'])
        except SopError:
            return False
        return actual=={'p.user':expected['p.assistant'],'p.assistant':expected['p.user']}
    by_turn[0]['exchanged']=sum(exchanged(r) for r in dialog if int(r['turn'])==0)
    return dict(original=stats(original),original_layouts=stats(filter(layout,original)),
                extra=stats(new),by_source={k:stats(r for r in rows if r['source']==k)
                                           for k in sorted(set(r['source'] for r in rows))},
                six_turns=by_turn)


if __name__=='__main__':
    assert V2
    out=SPEC.parent
    modes=['wireVSS','toolVSS']
    from report import estimates
    rows={m:json.loads((WORK/(m+'-test.json')).read_text()) for m in modes}
    wording={m:json.loads((WORK/(m+'-test-wording.json')).read_text()) for m in modes}
    for records in rows.values():
        for r in records:
            r['metrics']['new' if r['source'].startswith('studio-') else 'original']=r['metrics']['success']
    intervals=dict(test=estimates(rows,modes,731),wording=estimates(wording,modes,732))
    (out/'paired.json').write_text(json.dumps(intervals,indent=2)+'\n')
    report={}
    gestures=json.loads((WORK/'gesture-language.json').read_text())
    with (out/'gestures.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['model','kind','description','text','exact','changed'])
        for m in modes:
            for row in gestures[m]:
                w.writerow([m,row['kind'],row['version'],row['text'],int(row['exact']),int(row['changed'])])
    for m in modes:
        for tag in ['fit','test-report','dev-report']:
            file=m+'-'+tag+'.json'
            data=json.loads((WORK/file).read_text())
            if tag!='fit':assert data['manifest']==fingerprint()
            (out/file).write_text(json.dumps(data,indent=2)+'\n')
        report[m]=results(m)
    (out/'effects.json').write_text(json.dumps(report,indent=2)+'\n')
