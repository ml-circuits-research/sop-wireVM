"""Upper bound for the existing ctx-find operator given all prior user wires and oracle call choices."""
import json
from pathlib import Path
from wirevm import VM,parse
from wirevm.sop import REF,Wire

root=Path(__file__).parent
cases={'dialogue':{5:('Liora',None),7:('Rowan','Liora'),10:('Prague','Vienna'),29:('ZX834',None)},
       'site':{27:('Ash','Teo'),31:('KX730',None)}}


def inputs(row):
    for i,s in enumerate(row['input']):
        prefix='u'+row['turn']+'.s'+str(i)+'.'
        for w in parse(s):
            yield Wire(prefix+w.id,w.type,[(k,t,prefix+v if t==REF else v) for k,t,v in w.slots])


def examine(rows, index, target, stale):
    row=rows[index-1]
    context={w.id:w for prev in rows[:index-1] if prev['session']==row['session'] for w in inputs(prev)}
    vm=VM(ctxt=context)
    candidates=vm.load(list(inputs(row)))
    matches=[]
    for w in candidates:
        state=vm.fork()
        if state.check(state.call('tool.ctx-find',about=w.id)):
            continue
        added=state.step(state.call('tool.ctx-find',about=w.id))
        if added:
            words=[v for key in added for v in state.words_of(key)]
            matches.append(dict(call=str(state.trace[-1]),source=state.words_of(w.id),literals=words,
                                target=target in words,stale=stale in words))
    return dict(prompt=row['user'],target=target,old=stale,any_hit=any(m['target'] for m in matches),
                any_old=any(m['stale'] for m in matches),matches=matches)


if __name__=='__main__':
    report={}
    for suite,panel in cases.items():
        rows=json.loads((root/'smooth'/(suite+'.json')).read_text())['replies']
        report[suite]=[examine(rows,i,*pair) for i,pair in panel.items()]
    print(json.dumps(report,indent=2))
