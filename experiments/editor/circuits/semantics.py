"""Check declared effects against the source goals, independently of call names.

Replay with supplied programs. Never use these assertions to choose or repair a call.
Alternative utterances inherit the source goal. This cannot establish paraphrase quality.
"""
from collections import Counter
from dataclasses import replace
from math import ceil,sqrt
from hashlib import sha256
from multiprocessing import get_context
from pathlib import Path
import json
import os

from circuits.provider_check import check as reference
from dialogue.compile import Reference
from dialogue.scenarios import session
from references.sessions import make
from shared import WORK,HERE,episodes,batches_of_sessions,initial_state,live_step,fingerprint,parse,specification
from wirevm.tools.editor_scene import dimensions


def need(condition,message):
    if not condition:raise ValueError(message)


def stamp():
    paths=[Path(__file__),HERE/'circuits/provider_check.py',HERE/'dialogue/compile.py',HERE/'circuits/postconditions.py']
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in paths}


def verify_report(report,spec):
    need(report['auditors']==stamp(),'Recheck semantic controls after code changes')
    need(report['failed']==0 and not report['errors'],'Unresolved scenario failure')
    for split in ('train','dev','test'):
        counts=report['by_split'][split]
        need(sum(counts.values())==spec['counts'][split+'.turns'],'Missing cases '+split)
        for source in ('dialogue','references','studio','generated'):
            need(counts.get(source,0)>0,'Missing goal checks '+source)


def node(scene,name):
    obj,=(o for o in scene.objects if o.label==name and o.kind=='node')
    return obj


def edge(scene,a,b):
    ids=node(scene,a).id,node(scene,b).id
    item,=(o for o in scene.objects if (o.start,o.end)==ids)
    return item


def layout(scene,names,axis):
    # Flat boards have no hierarchy. A tree has one level, a flow one column.
    xy=[(node(scene,name).x,node(scene,name).y) for name in names]
    need(len(set(xy))==len(xy),'overlap')
    x,y=map(list,zip(*xy))
    if axis in ('row','tree'):need(len(set(y))==1 and x==sorted(x),'horizontal order')
    elif axis in ('column','flow'):need(len(set(x))==1 and y==sorted(y),'vertical order')
    elif axis=='grid':
        columns=ceil(sqrt(len(names)))
        xs,ys=sorted(set(x)),sorted(set(y))
        need(len(xs)==columns and len(ys)==ceil(len(names)/columns),'grid shape')
        need(xy==[(xs[i%columns],ys[i//columns]) for i in range(len(names))],'grid order')
    elif axis in ('ring','hub'):
        from math import hypot
        points=xy[int(axis=='hub'):]
        cx,cy=xy[0] if axis=='hub' else (sum(x)/len(x),sum(y)/len(y))
        radii=[hypot(a-cx,b-cy) for a,b in points]
        need(max(radii)-min(radii)<3,'uneven radii')
    else:raise ValueError(axis)


def studio(before,after,program,reply):
    _,op,*args=program
    scene=before.scene
    result=after.scene
    if op=='names':
        need(dict((k,n) for k,n,_ in after.names)==dict(zip(('user','assistant'),args,strict=True)),'swapped names')
        need(scene==result,'unexpected edit')
        return
    if op=='recall':
        fact=before.world.current()[args[0],'name']
        need(reply==fact.value+'.' and result==scene,'wrong recall')
        return
    need(before.world==after.world,'unexpected change in dialogue')
    if op=='connect':
        link=edge(result,*args)
        need(tuple(o for o in result.objects if o!=link)==scene.objects,'extra edits')
    elif op in ('layout','all'):
        names=args[1:] or [o.label for o in scene.nodes()]
        layout(result,names,args[0])
        need(len(scene.objects)==len(result.objects),'unexpected object count')
        for o in scene.objects:
            edited=result.get(o.id)
            need(o==replace(edited,x=o.x,y=o.y) if o.label in names else o==edited,'collateral edit')
    elif op in ('undo','redo'):
        # The first scene and first edit are compared below across turns.
        need(scene.objects!=result.objects,'unchanged undo or redo')
    elif op=='chart':
        need(dict(result.bars)==dict(zip(args[::2],args[1::2])),'chart data')
    elif op=='clear-chart':need(not result.bars,'chart not cleared')
    elif op=='export':need(scene==result,'export modified state')
    elif op=='new':
        item=node(result,args[0])
        need(item.shape==args[1] and tuple(o for o in result.objects if o!=item)==scene.objects,'node creation')
    elif op in ('at','box','shift','stretch','font','shape'):
        name,*delta=args
        o=node(scene,name)
        item=node(result,name)
        x,y=o.x,o.y
        w,h,font=dimensions(o)
        if op in ('at','box'):
            x,y=delta[:2]
            if op=='box':w,h=delta[2:]
        elif op=='shift':
            for direction,n in delta:
                x+=n*((direction=='right')-(direction=='left'))
                y+=n*((direction=='down')-(direction=='up'))
        elif op=='stretch':
            for direction,fixed,n in delta:
                change=n if direction in ('wider','taller') else -n
                if direction in ('wider','narrower'):
                    w+=change
                    x+=(change*((fixed=='left')-(fixed=='right'))+1)//2
                else:
                    h+=change
                    y+=(change*((fixed=='top')-(fixed=='bottom'))+1)//2
        elif op=='shape':need(item.shape==delta[0],'shape')
        else:font=delta[0]
        need((item.x,item.y)==(x,y),'wrong location')
        if op not in ('shape','font'):need(dimensions(item)[:2]==(w,h),'size')
        need(dimensions(item)[2]==font,'font size')
        need(tuple(item if k==o else k for k in scene.objects)==result.objects,'wrong object')
    else:
        a,b,*v=args
        obj=edge(scene,a,b)
        if op=='delete':expected=None
        elif op=='reverse':expected=replace(obj,start=obj.end,end=obj.start)
        elif op=='redirect':expected=replace(obj,end=node(scene,v[0]).id)
        elif op=='reconnect':expected=replace(obj,start=node(scene,v[0]).id)
        elif op in ('tip','tail'):
            expected=replace(obj,**{op:90*('right','bottom','left','top').index(v[0])})
        elif op in ('label','style'):expected=replace(obj,**{op:v[0]})
        elif op=='bend':
            p,q=node(scene,a),node(scene,b)
            y=(p.y+q.y)//2+(v[1] if v[0]=='down' else -v[1])
            expected=replace(obj,route=f'{(p.x+q.x)//2},{y}')
        else:raise ValueError(op)
        need(result.objects==tuple(expected if o==obj else o for o in scene.objects if expected or o!=obj),'wrong edge or attribute')


def goals(group,s):
    first=group[0]
    source,uid,split=(first[k] for k in ('source','session','split'))
    if source.startswith('talk-'):
        i=int(uid.split('-')[-1])
        if source.startswith('talk-reference-'):
            family,expected,actions=make(split,i)
            need((family,expected)==(source,uid),'reference source')
            return 'references',actions,None
        family,labels,actions=session(split,i)
        need(source=='talk-'+family and uid==f'talk-{split}-{i}','dialogue source')
        ref=Reference(labels)
        if first.get('paired_board'):
            ref.labels={o.label:o.colour for o in s.scene.nodes()}
            ref.arrows=[(s.scene.get(o.start).label,s.scene.get(o.end).label) for o in s.scene.objects if o.kind=='edge']
        return 'dialogue',actions,ref
    if source.startswith('studio-'):
        case=STUDIO[uid]
        need((case.split,'studio-'+case.domain)==(split,source),'studio source')
        return 'studio',case.turns,None
    if source=='generated':
        return 'generated',[None]*(len(group)-1)+[CORE[uid]],None
    return None,[],None


def batch(groups):
    from circuits.postconditions import check_goal
    counts=Counter()
    failures=[]
    for group in groups:
        first=group[0]
        split,source=first['split'],first['source']
        row=first
        try:
            if not source.startswith(('studio-','talk-')) and source!='generated':
                counts[split,'execution_only.'+source]+=sum(r['example']!='context' for r in group)
                continue
            s=initial_state(first)
            family,actions,ref=goals(group,s)
            history=[s.scene.objects]
            for row,goal in zip(group,actions,strict=True):
                a,out=live_step(s,row)
                key=family
                if family=='references':
                    reference(s,row,goal,Counter(),(a,out))
                elif family=='dialogue':
                    need(row['text'].endswith(goal.text),'unmatched scenario wording')
                    ref.expect(goal,a,out['response'])
                    if goal.action in ('select','paint','arrow','delete','undo','redo'):
                        need(s.world==a.world,'unexpected dialogue effect')
                        if goal.action=='select':need(a.scene.get(a.focus).label==goal.subject,'selection')
                    else:need((s.scene,s.focus)==(a.scene,a.focus),'unexpected drawing effect')
                elif family=='studio':
                    if row['example']=='base':need(goal[0]==row['text'],'changed request')
                    studio(s,a,goal,out['response'])
                    if goal[1] in ('undo','redo'):need(a.scene.objects==history[int(goal[1]=='redo')],'restoration')
                    history.append(a.scene.objects)
                elif goal is None:key='execution_only.setup'
                else:
                    kind,text,form,slots=goal
                    if row['example']=='base':need(text==row['text'],'changed generated request')
                    if not check_goal(s,a,kind,slots,out):
                        key='execution_only.generated.'+kind
                if row['example']!='context':counts[split,key]+=1
                s=a
        except Exception as err:
            counts[split,'failed']+=1
            if len(failures)<8:
                import traceback
                failures.append([source,row['session'],row['turn'],row['text'],repr(err),traceback.format_exc().splitlines()[-4:]])
    return counts,failures


def audit(splits):
    from revision_clients import examples
    from clients import samples
    global STUDIO,CORE
    if not __debug__:raise ValueError('Assertions required')
    STUDIO={e.uid:e for e in examples()}
    CORE={uid:data for uid,*data in samples()}
    auditors=stamp()
    totals=Counter()
    errors=[]
    with get_context('fork').Pool(int(os.getenv('WIREVM_SIM_WORKERS','6'))) as pool:
        for i,(n,failures) in enumerate(pool.imap(batch,batches_of_sessions(episodes(splits)))):
            totals.update(n)
            if failures and len(errors)<30:
                for failure in failures[:2]:print(failure,flush=True)
                errors+=failures
            if i%300==0:print(i,sum(totals.values()),len(errors),flush=True)
    report=dict(dataset=fingerprint(),auditors=auditors,by_split={split:{k:n for (s,k),n in sorted(totals.items()) if s==split} for split in splits},
                failed=sum(totals[split,'failed'] for split in splits),errors=errors)
    print(report['by_split'],flush=True)
    if splits==('train','dev','test'):
        (WORK/'semantic-inspection.json').write_text(json.dumps(report,indent=2)+'\n')
        verify_report(report,specification())
        (WORK/'semantic-check.json').write_text(json.dumps(report,indent=2)+'\n')
    elif errors:raise ValueError('Scenario mismatch')


if __name__=='__main__':
    import sys
    audit(tuple(sys.argv[1:]) or ('train','dev','test'))
