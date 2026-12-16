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


if __name__=='__main__':main(sys.argv[1])
