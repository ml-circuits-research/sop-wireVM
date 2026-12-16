"""Private customer and final-state judge. No goal data or role labels enter a policy."""
from dataclasses import replace
from xml.etree import ElementTree as ET

from wirevm.tools.drawing import Frame, Scene, menu, move, apply
from wirevm.tools.drawing_scene import CAT
from wirevm.tools.drawing_check import issues
from wirevm.tools.drawing_svg import render


class InvalidGoal(ValueError):
    pass


def expected(task,limit=None):
    # Independent value-level specification. Never invoke an edit to make a goal.
    objects={}
    def add(kind,name,**values):
        k='obj'+str(1+len(objects))
        objects[k]=dict(id=k,kind=kind,label=name,colour='grey',background='',size='medium',
                        shape='rounded',style='solid',members=(),start='',end='')|values
        return k
    def ref(name):
        for key,o in objects.items():
            if o['label']==name:
                return key
        raise InvalidGoal(name)
    for name,shade in task.nodes:
        add('node',name,colour=shade)
    for instruction in task.turns[:limit]:
        op,*a=instruction['change']
        if op=='stop':
            continue
        if op=='group':
            add('group',a[-1],members=tuple(sorted(map(ref,a[:-1]))))
        elif op=='add':
            add('node',a[0])
        elif op=='arrow':
            edge=add('edge','',start=ref(a[0]),end=ref(a[1]))
        elif op=='redirect':
            objects[edge]['end']=ref(a[0])
        elif op=='label':
            objects[edge]['label']=a[0]
        else:
            key={'large':'size','rename':'label','colour':'colour'}[op]
            objects[ref(a[0])][key]=a[1]
    return objects


def same(scene,target):
    return {o.id:vars(o) for o in scene.objects}==target


def visible(svg,target):
    if issues(svg):
        return False
    root=ET.fromstring(svg)
    for el in root.iter():
        el.tag=el.tag.rsplit('}',1)[-1]
    actual={g.get('id'):g for g in root.findall('g')}
    if actual.keys()!=target.keys():
        return False
    for key,item in target.items():
        g=actual[key]
        if g.get('data-kind')!=item['kind'] or g.findtext('text','')!=item['label']:
            return False
        if item['kind']=='edge':
            if (g.get('data-from'),g.get('data-to'))!=(item['start'],item['end']):
                return False
        elif item['kind']=='group':
            if sorted(g.get('data-members').split())!=list(item['members']):
                return False
        else:
            rect=g.find('rect')
            if rect.get('stroke')!=CAT['colour'][item['colour']]:
                return False
            if item['size']=='large' and int(rect.get('height'))<=78:
                return False
            if item['size']=='medium' and int(rect.get('height'))!=78:
                return False
    return True


def released(step,f,choice):
    if step.get('question')!=choice.args['problem']:
        return False
    if step['question']=='which':
        return len(f.found or ())>1 and any(f.scene.get(i).label==step['change'][1] or
                f.scene.get(i).label==step['change'][2] for i in f.found)
    return True


def prerequisite(step,f):
    return not step.get('question') or step['question']==f.question


def mistake(change,choice,frame):
    if choice.op=='stop':
        return 'early stop'
    if choice.op=='ask':
        return 'unnecessary or wrong question'
    if choice.op=='arrow' and change[0]=='arrow':
        ends=[frame.scene.get(choice.args[k]).label for k in ('from','to')]
        return 'direction' if ends==change[:0:-1] else 'object'
    if choice.op=='set':
        return 'property'
    return 'object or operation'


def run(task,inputs,choose,*,intervention=None,mask=False):
    scene=Scene.initial(task.nodes)
    history=[]
    log=[]
    first=''
    completed=0
    for i,step in enumerate(task.turns):
        text=step['text']
        unchanged=step['change']==['stop']
        f=Frame(scene,((text,inputs[text]),),history=tuple(history))
        edited=False
        for _ in range(3):
            choices=menu(f)
            public=replace(f,found=()) if mask and f.found is not None else f
            assert menu(public)==choices
            pick=choose(public,choices)
            if intervention:
                pick=intervention(task,i,f,choices,pick)
            assert pick in choices
            result=apply(f,pick)
            row=dict(turn=i,user=text,op=pick.op,arguments=pick.args,action=pick.key,status=result.status,
                     calls=list(result.calls),response=result.message,error=result.error)
            log.append(row)
            if unchanged and pick.op=='stop' and all(s for _,s in f.messages):
                completed+=1
                edited=True
                history.append((tuple(s for s,_ in f.messages),pick.key,result.message))
                break
            if unchanged and pick.op not in ('find','ask','stop'):
                first=first or 'unwanted edit'
                if result.status=='valid':
                    scene=result.frame.scene
                break
            if result.status in ('stop','conflict','invalid'):
                first=first or {'stop':'early stop','invalid':'visual','conflict':'refused edit'}[result.status]
                break
            if pick.op=='find':
                f=result.frame
                text=''
                continue
            if pick.op=='ask':
                if not released(step,f,pick):
                    first=first or 'unnecessary or wrong question'
                    break
                text=step['reply']
                f=result.frame.answer(text,inputs[text])
                continue
            if not prerequisite(step,f):
                first=first or 'premature edit'
                scene=result.frame.scene
                break
            scene=result.frame.scene
            goal=expected(task,i+1)
            if not same(scene,goal):
                first=first or mistake(step['change'],pick,f)
                if step.get('correction'):
                    # A correction refers to an actual connection, never a missing or invented one.
                    edges=[o for o in scene.objects if o.kind=='edge']
                    if not edges or [scene.get(k).label for k in (edges[-1].start,edges[-1].end)]!=step['change'][1:]:
                        break
            history.append((tuple(s for s,_ in f.messages),pick.key,result.message))
            edited=True
            completed+=1
            break
        if not edited:
            first=first or 'no action'
            break
    target=expected(task)
    svg=render(scene)
    ok=completed==len(task.turns) and same(scene,target) and visible(svg,target)
    return dict(uid=task.uid,family=task.family,style=task.style,success=int(ok),turns=log,
                first=first or ('' if ok else 'final state or SVG'),svg=svg)


def oracle_prefix(task,index,frame,options):
    target=expected(task,index+1)
    valid=[]
    for c in options:
        if c.op in ('ask','find','stop'):
            continue
        after=apply(frame,c)
        if after.status=='valid' and same(after.frame.scene,target):
            valid.append(c)
    return valid
