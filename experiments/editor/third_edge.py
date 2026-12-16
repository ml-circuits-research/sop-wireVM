"""Counterfactual test on the omitted edge position. Keep the text fixed and exchange two labels."""
from distribute import *
from compare import effect


def swap(rows):
    for row in rows:
        if row['split']!='test':continue
        s=restore(row['state'])
        edges=[o for o in s.scene.objects if o.kind=='edge']
        call,=parse(row['calls'])
        k=call.get('edge') or call.get('target')
        assert len(edges)==3 and k in [e.id for e in edges[:2]]
        first=s.scene.get(s.scene.get(k).end)
        last=s.scene.get(edges[-1].end)
        def renamed(o):
            if o==first:return replace(o,label=last.label)
            if o==last:return replace(o,label=first.label)
            return o
        session=Session.start(replace(s.scene,objects=tuple(map(renamed,s.scene.objects))))
        r=Request(session,row['text'],row['syntax'])
        # Recompute the reference effect through the tools on the changed scene.
        call.slots=[(role,t,edges[-1].id if value==k else value) for role,t,value in call.slots]
        vm=session.begin(row['syntax'])
        vm.step(call)
        yield r,close(vm)


def main(mode):
    assert V2
    cases=list(swap(records(SPACE+'/studio-connections')))
    m=Wires(mode,'cuda',weights=quantize(mode)[1])
    stats=Counter()
    for j in range(0,len(cases),96):
        batch=cases[j:j+96]
        for (_,target),out in zip(batch,m.run([x for x,_ in batch]),strict=True):
            stats['total']+=1
            stats['correct']+=not out.error and effect(out.session)==effect(target)
            stats['refused']+=bool(out.error)
    print(mode,stats)
    (SPEC.parent/(mode+'-third-edge.json')).write_text(json.dumps(stats,indent=2)+'\n')


def compare_sources():
    """Use the main, uncompressed checkpoints and the same label exchange for all policies."""
    assert V2
    cases=list(swap(records(SPACE+'/studio-connections')))
    report={'manifest':fingerprint(),'models':{}}
    for mode in ['wireVSS','toolVSS','toolLLM']:
        predictions=json.loads((WORK/(mode+'-test.json')).read_text())
        primary=[x for x in predictions if x['source']=='studio-connections']
        assert len(primary)==len(cases)
        expected=Counter()
        chosen=Counter()
        errors=0
        for x,(request,_) in zip(primary,cases,strict=True):
            assert x['text']==request.text
            call,=parse(x['target'])
            expected[call.get('edge') or call.get('target')]+=1
            try:program=parse(x['program'])
            except SopError:program=[]
            key=(program[0].get('edge') or program[0].get('target')) if program else None
            chosen[key or 'missing']+=1
            errors+=not x['metrics']['success']
        model=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
        success=0
        for j in range(0,len(cases),64):
            batch=cases[j:j+64]
            outputs=model.run([r for r,_ in batch])
            for (_,goal),out in zip(batch,outputs,strict=True):
                success+=not out.error and effect(out.session)==effect(goal)
        report['models'][mode]=dict(total=len(cases),requested=expected,chosen=chosen,
                                    original_correct=len(cases)-errors,third_correct=success)
        print(mode,report['models'][mode],flush=True)
        del model
    (SPEC.parent/'comparison'/'edge-bindings.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1]=='--all':compare_sources()
    else:main(sys.argv[1])
