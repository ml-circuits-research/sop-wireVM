"""Single frozen comparison, paired outcomes, and one intervention per component."""
import json, hashlib
from collections import Counter,defaultdict
from pathlib import Path
from functools import partial
import numpy as np

from scenarios import WORK,HERE,frozen
from fit import MODEL,PILOT
from course import run,expected,prerequisite,released,same
from wirevm.tools.terminal_choice import Model
from wirevm.tools.drawing_policy import Policy,context
from wirevm.tools.drawing import apply
from wirevm.vm import Refused
from webmeet import load

CONTROL={'find','ask','stop'}


def repair(which,policy,task,i,f,choices,pick):
    """Only re-select from public options. No new menu or injected action is allowed."""
    step=task.turns[i]
    def best(candidates):
        if not candidates:
            return pick
        scores=policy.model.scores(context(f,choices))
        return max(candidates,key=lambda c:scores[choices.index(c)])
    if which=='ask':
        if not prerequisite(step,f):
            ask=[c for c in choices if c.op=='ask' and released(step,f,c)]
            if ask:
                return best(ask)
        if pick.op=='ask':
            return best([c for c in choices if c.op!='ask'])
        return pick
    if which=='referent' and step.get('selector') and f.found is None:
        return best([c for c in choices if c.op=='find' and c.args['query']==step['selector']])
    if pick.op in CONTROL:
        return pick
    # Reach the requested state by one legal edit, keeping past mistakes if no such edit exists.
    goal=expected(task,i+1)
    valid=[]
    for c in choices:
        if c.op not in CONTROL:
            try:
                if same(f.scene.edit(c.op,c.args)[0],goal):
                    valid.append(c)
            except Refused:
                pass
    if which=='operation':
        return best([c for c in choices if any(c.op==v.op for v in valid)])
    if which=='binding':
        return best([v for v in valid if v.op==pick.op])
    if which=='referent' and pick.op=='arrow' and valid:
        # Fix the set of objects, never tell the model the orientation.
        return best([c for c in choices if c.op=='arrow' and any(v.op=='arrow' and
                    set(c.args.values())==set(v.args.values()) for v in valid)])
    return pick


def stats(rows):
    pairs=defaultdict(list)
    for r in rows:
        pairs[r['family'],r['style']].append(r['success'])
    assert len(pairs)==48 and all(len(p)==2 for p in pairs.values())
    return dict(total=len(rows),complete=sum(r['success'] for r in rows),
                both=sum(all(p) for p in pairs.values()),
                styles={k:sum(sum(v) for (_,s),v in pairs.items() if s==k) for k in ('standard','varied')},
                failures=dict(Counter(r['first'] for r in rows if not r['success'])),
                invalid=sum(t['status']=='invalid' for r in rows for t in r['turns']))


def difference(a,b):
    blocks=defaultdict(list)
    for x,y in zip(a,b,strict=True):
        assert x['uid']==y['uid']
        blocks[x['family']].append(x['success']-y['success'])
    assert len(blocks)==24 and all(len(p)==4 for p in blocks.values())
    deltas=np.array([np.mean(v) for v in blocks.values()])
    means=np.random.default_rng(731).choice(deltas,size=(10000,len(deltas))).mean(axis=1)
    return [round(100*x,2) for x in (np.mean(deltas),*np.quantile(means,[.025,.975]))]


def evaluate():
    tasks,inputs=frozen('test')
    rows=dict(reference=json.loads((WORK/'reference.json').read_text()))
    for name,path in [('simple',None),('small',PILOT),('trained',MODEL)]:
        policy=Policy(Model.load(path) if path else Model())
        rows[name]=[run(t,inputs,policy) for t in tasks]
    rows['masked']=[run(t,inputs,policy,mask=True) for t in tasks]
    for which in ('operation','referent','ask','binding'):
        rows[which]=[run(t,inputs,policy,intervention=partial(repair,which,policy)) for t in tasks]
    metrics={k:stats(v) for k,v in rows.items()}
    for name,values in metrics.items():
        print(name,values,flush=True)
    assert all(r['uid']==t.uid for batch in rows.values() for r,t in zip(batch,tasks,strict=True))
    compare={a+' minus '+b:difference(rows[a],rows[b]) for a,b in [
        ('small','simple'),('trained','simple'),('trained','small'),('trained','masked'),('trained','reference')]}
    (WORK/'runs.json').write_text(json.dumps(rows))
    print(compare,flush=True)
    # A broken renderer would need a separate counterfactual. Don't silently count refused edits as geometry.
    visual=dict(failed_checks=metrics['trained']['invalid'])
    if visual['failed_checks']==0:
        visual['replace_invalid_only']=metrics['trained']['complete']
    transfer,readings=load()
    results=[run(t,readings,policy) for t,_,_ in transfer]
    (WORK/'transfer.json').write_text(json.dumps(results))
    grouped=defaultdict(list)
    for r in results:
        grouped[r['family']].append(r['success'])
    original=[r for r in results if any(x['turn']==3 for x in r['turns'])]
    web=dict(total=len(results),reached_last=len(original),complete=sum(r['success'] for r in results),
             macro_pct=round(100*np.mean([np.mean(v) for v in grouped.values()]),2),
             by_operation={k:[sum(v),len(v)] for k,v in grouped.items()},
             failures=dict(Counter(r['first'] for r in results if not r['success'])))
    print('WebMeet',web)
    return dict(frozen=metrics,paired_percentage_points=compare,visual=visual,webmeet=web,
                models={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                        for p in (PILOT,MODEL)})


if __name__=='__main__':
    (HERE/'results.json').write_text(json.dumps(evaluate(),indent=2)+'\n')
