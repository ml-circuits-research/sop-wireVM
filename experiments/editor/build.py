"""Replay grounded user goals. The evaluator never sees these goal annotations."""
from traces import *
from clients import samples, NAMES, PEOPLE
from wirevm.tools.editor_scene import SIZES,BOOK


def draw(ep,kind,text,form,slots,syntax=None):
    x,y,z,c,shape,pet=(slots.get(k) for k in 'XYZCSP')
    def run(v):
        scene=v.scene
        def ref(name):
            literal(v,name)
            return obj(v,name)
        def checked(action,**kw):
            return do(v,action,**kw)
        if kind.startswith('new-') or kind.startswith('create') or kind=='series':
            checked('node',name=literal(v,x))
            node=v.focus
            if shape and BOOK['shape'][shape.casefold()]!='rounded':
                paint(v,node,'shape',shape)
            if kind=='create-colour':
                paint(v,node,'colour',c)
            if kind=='create-forward':
                link(v,node,ref(y))
            elif kind=='create-back':
                link(v,ref(y),node)
            elif kind.startswith('new-') or kind=='series':
                rel=kind[4:].removesuffix('of') if kind!='series' else 'below'
                checked('place',target=node,relation='p.'+rel,anchor=ref(y))
                if kind=='series':
                    link(v,ref(y),node)
            new=v.scene.get(node)
            if new.label!=x or shape and new.shape!=BOOK['shape'][shape.casefold()]:
                raise Refused('creation mismatch')
        elif kind in ('shape','shape-colour'):
            checked('shape',shape=literal(v,shape))
            if kind=='shape-colour':
                paint(v,v.focus,'colour',c)
        elif kind=='arrow' or kind=='chain':
            link(v,ref(x),ref(y))
            if kind=='chain':
                link(v,ref(y),ref(z))
        elif kind=='group':
            group(v,ref(x),ref(y),z)
        elif kind in ('disconnect','reverse','redirect','label','dashed','solid','dotted','reconnect'):
            edges=[o.id for o in scene.objects if o.kind=='edge']
            if len(edges)!=1:
                raise Refused('edge ambiguity')
            e=edges[0]
            if kind in ('disconnect','reverse'):
                assert (scene.get(e).start,scene.get(e).end)==(ref(x),ref(y))
                if kind=='disconnect':
                    checked('remove',target=e)
                else:
                    checked('reverse',edge=e)
            elif kind=='redirect':
                checked('redirect',edge=e,to=ref(x))
            elif kind=='reconnect':
                checked('reconnect',edge=e,start=ref(x))
            elif kind=='label':
                paint(v,e,'label',x)
            else:
                paint(v,e,'style',kind)
        elif kind=='layout':
            pair,=checked('pair',first=ref(x),second=ref(y))
            selection,=checked('include',selection=pair,member=ref(z))
            checked('layout',members=selection,axis='p.column')
        elif kind=='ask-to' or kind=='ask-from':
            checked('ask-link',problem='issue.'+kind[4:],anchor=ref(x if kind=='ask-to' else y))
        elif kind=='reply':
            q,anchor,_=v.pending
            if q=='to':
                link(v,anchor,ref(x))
            else:
                link(v,ref(x),anchor)
        elif kind in ('inventory','clear','clear-chart','undo','redo','reset','export','explain'):
            checked(kind,revision=v.revision)
        elif kind=='count':
            unit='edge' if 'arrow' in form or 'edge' in form else 'box' if 'box' in form else 'node' if re.search('node|shape|figure',form) else 'object'
            checked('count',kind='p.'+unit)
        elif kind in ('cancel','help','examples'):
            checked(kind,source='user')
        elif kind=='scope':
            utter(v,'scope')
        elif kind=='chart':
            checked('ask',problem='issue.data')
        elif kind in ('bars','points'):
            for name,n in slots['pairs']:
                checked('bar',label=literal(v,name),amount=literal(v,n))
            assert dict(v.scene.bars)=={k:float(n) for k,n in slots['pairs']}
        elif kind in ('user','bot','both','inverse','remember'):
            if kind=='remember':
                checked('dialog-name',owner=literal(v,pet),name=literal(v,x))
            else:
                if kind in ('inverse','bot'):
                    checked('dialog-name',owner='p.assistant',name=literal(v,y if kind=='inverse' else x))
                if kind!='bot':
                    checked('dialog-name',owner='p.user',name=literal(v,x))
                if kind=='both':
                    checked('dialog-name',owner='p.assistant',name=literal(v,y))
        elif kind in ('whoami','whoareyou','recall'):
            owner=literal(v,pet) if kind=='recall' else 'p.user' if kind=='whoami' else 'p.assistant'
            checked('dialog-recall',owner=owner)
        else:
            target=v.focus if kind.endswith('-focus') else ref(x)
            op=kind.removesuffix('-focus')
            if op=='rename':
                checked('rename',target=target,name=literal(v,y))
            elif op in ('inspect','select','copy','ungroup','delete'):
                checked(op,target=target)
                if op=='delete':
                    assert not any(target in (o.id,o.start,o.end,*o.members) for o in v.scene.objects)
            elif op=='swap':
                checked('swap',target=target,other=ref(y))
            elif op in ('at','dimensions'):
                keys=['x','y'] if op=='at' else ['w','h']
                checked(op,target=target,**{dict(w='width',h='height').get(k,k):literal(v,slots[k]) for k in keys})
            elif op in ('down','up','left','right','bottom-row'):
                direction=op if op!='bottom-row' else 'bottom'
                if 'bottom' in form: direction='bottom'
                elif 'top' in form: direction='top'
                elif 'at the left' in form or 'at the right' in form: direction='far'+op
                checked('move',target=target,position='p.'+direction)
                if op=='bottom-row':
                    for other in (y,z):
                        checked('place',target=ref(other),anchor=target,relation='p.row')
            elif op in ('below','above','leftof','rightof','row','column'):
                checked('place',target=target,anchor=ref(y),relation='p.'+op.removesuffix('of'))
            elif op=='reshape':
                paint(v,target,'shape',shape)
            elif op=='background':
                paint(v,target,'background',c)
            elif op in ('grow','shrink','bigger-colour','colour-bigger','smaller-colour','colour','colour-both'):
                if op in ('colour','colour-both','colour-bigger'):
                    paint(v,target,'colour',c)
                if op=='colour-both':
                    paint(v,ref(y),'colour',c)
                if op not in ('colour','colour-both'):
                    sign=-1 if op in ('shrink','smaller-colour') else 1
                    checked('scale',target=target,direction='p.shrink' if sign<0 else 'p.grow')
                    assert (SIZES[v.scene.get(target).size]-SIZES[scene.get(target).size])*sign>0
                if op in ('bigger-colour','smaller-colour'):
                    paint(v,target,'colour',c)
                if 'colour' in op:
                    assert v.scene.get(target).colour==c.casefold()
            else:
                raise ValueError(op)
    return ep.turn(text,run,syntax)


def session(uid,k,text,form,a,readings,source='generated',syntax=None):
    r=random.Random(uid)
    x,y,z=(a.get(key) for key in 'XYZ')
    if x and x==y or y and y==z or x and x==z:
        raise Refused('duplicate arguments')
    keep=[]
    avoid=[v for v in (x,y,z) if v]
    if k in ('arrow','group','chain','swap','disconnect','reverse','layout','bottom-row','colour-both',
             'below','above','leftof','rightof','row','column'):
        keep=[x,y]+([z] if k in ('layout','bottom-row','chain') else [])
    elif k in ('redirect','reconnect'):
        keep=[x,y,z]
    elif k in ('label','dashed','dotted','solid'):
        keep=[y,z]
    elif k in ('create-forward','create-back','series') or k.startswith('new-'):
        keep=[y]
    elif k=='ask-from':
        keep=[y]
    elif k=='reply':
        keep=[x,y]
    elif k in ('ungroup',):
        keep=[y,z]
    elif k in ('at','dimensions','copy','inspect','select','rename','reshape','colour','background','grow',
               'shrink','bigger-colour','colour-bigger','smaller-colour','down','up','left','right','delete','ask-to') or k.endswith('-focus'):
        keep=[x]
    scene=scene_for(uid,keep,avoid)
    if k in ('reverse','disconnect','redirect','reconnect','label','dashed','dotted','solid'):
        start,end=(x,y) if k in ('reverse','disconnect') else (y,z)
        scene,_=scene.add('edge','',start=scene.find(start)[0],end=scene.find(end)[0])
    if k=='ungroup':
        scene,_=scene.add('group',x,members=tuple(sorted((scene.find(y)[0],scene.find(z)[0]))))
    if k=='delete' and r.random()<.5:
        node=scene.find(x)[0]
        scene,_=scene.add('edge','',start=node,end=next(o.id for o in scene.nodes() if o.id!=node))
    ep=Episode(source,uid,scene,readings)
    if k.endswith('-focus'):
        draw(ep,'select',f'Select {x}.','',dict(X=x))
    if k in ('undo','redo','reset','explain'):
        name=r.choice([n for n in NAMES if not scene.find(n)])
        draw(ep,'create',f'Draw a node called {name}.','',dict(X=name))
        if k=='redo':
            draw(ep,'undo','Undo.','',{})
    if k in ('whoami','whoareyou','recall') and r.random()<.78:
        if k=='recall':
            n=r.choice(['Leo','Judy','Lynx','Neo'])
            p=a['P']
            draw(ep,'remember',f'My {p} is named {n}.','',dict(P=p,X=n))
        else:
            me,you=r.sample(list(dict.fromkeys(PEOPLE)),2)
            draw(ep,'user',f'My name is {me}.','',dict(X=me))
            draw(ep,'bot',f'Your name is {you}.','',dict(X=you))
    if k=='points':
        draw(ep,'chart','Show me a bar chart.','',{})
    if k=='clear-chart':
        draw(ep,'bars','Bar chart: March 12, April 23.','',dict(pairs=[('March','12'),('April','23')]))
    if k=='reply':
        way='from' if re.search(r'\bfrom\b',form) else 'to' if re.search(r'\bto\b',form) else r.choice(['from','to'])
        draw(ep,'ask-'+way,f'Draw an arrow {("to" if way=="from" else "from")} {y}.','',dict(X=y,Y=y))
    draw(ep,k,text,form,a,syntax)
    return ep

def distinct():
    seen=set()
    for item in samples():
        key=normalized(item[2])
        if key not in seen:
            seen.add(key)
            yield item


def batch(item):
    try:
        return session(*item,READINGS).rows,None
    except Refused as e:
        return [],str(e).split(' obj')[0]


if __name__=='__main__':
    from multiprocessing import get_context
    READINGS=Readings('rvss').known
    stats=Counter()
    with get_context('fork').Pool(12) as workers,gzip.open(WORK/'generated.csv.gz','wt',compresslevel=2) as stream:
        w=csv.DictWriter(stream,fieldnames=HEADER,lineterminator='\n')
        w.writeheader()
        for i,(rows,why) in enumerate(workers.imap(batch,distinct(),chunksize=128)):
            if why:
                stats['drop.'+why]+=1
            else:
                stats['turns']+=len(rows)
                stats['sessions']+=1
                w.writerows(rows)
            if i%20000==0:
                print(i,stats,flush=True)
    print(stats)
    (WORK/'generated.counts').write_text(json.dumps(stats,indent=2))
