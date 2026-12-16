"""Before fitting, measure candidate availability. The two literal probes never reach a policy."""
import json
from collections import Counter
from webmeet import load
from scenarios import HERE
from course import expected,same
from wirevm.tools.drawing import menu,Frame,apply,Scene
from wirevm.tools.drawing_scene import Item
from wirevm.sop import parse
from wirevm.vm import Refused


def audit():
    sources,inputs=load()
    n=Counter()
    roles=Counter()
    examples={}
    for t,_,_ in sources:
        n['total']+=1
        scene=Scene(tuple(Item(**r) for r in expected(t,3).values()),3,6)
        goal=expected(t)
        text=t.turns[-1]['text']
        sop=inputs[text]
        f=Frame(scene,((text,sop),))
        options=menu(f)
        names={c.args['name'] for c in options if c.op=='node'}
        n['contains_either']+=bool(names.intersection({'Thanks','I'}))
        for term in ('Thanks','I'):
            n['contains_'+term]+=term in names
        correct=False
        for c in options:
            if c.op in ('find','ask','stop'):
                continue
            try:
                if same(scene.edit(c.op,c.args)[0],goal):
                    correct=True
                    break
            except Refused:
                pass
        n['correct_edit_in_menu']+=correct
        wires=parse(sop)
        labels=set(t.turns[-1]['change'][1:])
        if t.family=='large':
            labels.remove('large')
        n['missing_value']+=not {v.casefold() for v in labels}<={x.casefold() for w in wires for _,x in w.strings()}
        for w in wires:
            for k,v in w.strings():
                if v=='Thanks':
                    path=tuple((k2,u.get('verb')) for u in wires for k2,y in u.refs() if y==w.id)
                    role=str((w.type,k,w.get('verb'),path))
                    roles[role]+=1
                    examples.setdefault(role,(text,sop))
    result=dict(counts=n,thanks_roles=roles,examples=examples)
    (HERE/'menu-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(n,roles)

if __name__=='__main__':
    audit()
