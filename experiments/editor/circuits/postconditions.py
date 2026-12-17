"""Independent postconditions for sampled client goals. No parsing of user wording."""
from wirevm.tools.editor_scene import BOOK,SIZES,dimensions
from wirevm.sop import parse


def check_goal(before,after,kind,args,out):
    from circuits.semantics import node,edge,need,layout
    s=before.scene
    a=after.scene
    x,y,z,c,shape,role=(args.get(k) for k in 'XYZCSP')
    op=kind.removesuffix('-focus')
    def linked(first,second):
        edge(a,first,second)
    def at(o,rel,anchor):
        dx,dy=o.x-anchor.x,o.y-anchor.y
        need(dict(below=dy>0,above=dy<0,rightof=dx>0,leftof=dx<0,row=dy==0,column=dx==0)[rel],'wrong relative position')
    def facts(world):
        return {(world.path(k),field):f for (k,field),f in world.current().items() if f.positive}
    if op in ('user','bot','both','inverse','remember','whoami','whoareyou','recall'):
        need(s==a,'name operation changed the board')
        key='user/'+role.lower() if role else ''
        if op in ('whoami','whoareyou','recall'):
            who=dict(whoami='user',whoareyou='assistant',recall=key)[op]
            fact=facts(before.world).get((who,'name'))
            finding,=(w for w in parse(out['trace']) if w.type=='dialog.finding')
            need(finding.get('field')=='name','wrong field')
            if fact:
                need((finding.get('subject'),finding.get('content'))==(fact.subject,fact.value),'wrong identity')
            else:need(finding.get('status')=='unknown','invented name')
        else:
            expected=dict(user={'user':x},bot={'assistant':x},both={'user':x,'assistant':y},
                          inverse={'assistant':y,'user':x},remember={key:x})[op]
            actual=facts(after.world)
            for who,value in expected.items():
                need(actual[who,'name'].value==value,'wrong name')
        return True
    need(before.world==after.world,'drawing changed personal data')
    if op in ('shape','shape-colour','series') or op.startswith(('create','new-')):
        additions=[o for o in a.nodes() if o.id not in {p.id for p in s.nodes()}]
        o,=additions
        if op not in ('shape','shape-colour'):need(o.label==x,'wrong node label')
        if shape:need(o.shape==BOOK['shape'][shape.lower()],'wrong shape')
        if op.endswith('colour'):need(o.colour==c.lower(),'wrong new colour')
        if op in ('create-back','series'):linked(y,x)
        if op=='create-forward':linked(x,y)
        if op.startswith('new-') or op=='series':at(o,op[4:] if op!='series' else 'below',node(a,y))
    elif op in ('arrow','chain'):
        linked(x,y)
        if op=='chain':linked(y,z)
    elif op in ('label','redirect','reconnect','solid','dashed','dotted','disconnect','reverse'):
        if op=='reverse':linked(y,x)
        elif op=='disconnect':need(not any(o.kind=='edge' for o in a.objects),'edge not removed')
        elif op=='redirect':linked(y,x)
        elif op=='reconnect':linked(x,z)
        else:
            link=edge(a,y,z)
            need(link.label==x if op=='label' else link.style==op,'edge attribute')
    elif op=='group':
        group,=(o for o in a.objects if o.kind=='group' and o.label==z)
        need({a.get(k).label for k in group.members}=={x,y},'group members')
    elif op=='layout':layout(a,[x,y,z],'column')
    elif op in ('bars','points'):need(dict(a.bars)=={k:float(n) for k,n in args['pairs']},'wrong chart')
    elif op=='clear-chart':need(not a.bars,'chart not cleared')
    elif op=='clear':need(not a.objects,'objects remain')
    elif op=='cancel':need(not after.pending,'pending issue')
    elif op in ('ask-from','ask-to'):
        need(after.pending[0]==op[4:] and a.get(after.pending[1]).label==(x if op=='ask-to' else y),'wrong open end')
    elif op=='reply':
        if before.pending[0]=='to':linked(y,x)
        else:linked(x,y)
    elif op in ('undo','reset','redo'):
        need(s.objects!=a.objects,'no restoration')
    elif op in ('count','chart','examples','help','scope','inventory','explain','export'):
        return False
    elif op in ('delete','ungroup'):
        need(any(o.label==x for o in s.objects) and not any(o.label==x for o in a.objects),'wrong deletion')
    else:
        old=node(s,x)
        if kind.endswith('-focus'):need(old.id==before.focus,'wrong initial selection')
        o=a.get(old.id)
        if op=='rename':need(o.label==y,'wrong label')
        elif op=='reshape':need(o.shape==BOOK['shape'][shape.lower()],'wrong shape')
        elif op=='background':need(o.background==c.lower(),'wrong background')
        elif op=='select':need(after.focus==o.id,'wrong selection')
        elif op=='inspect':return False
        elif op=='copy':
            copy,=(i for i in a.objects if i.id not in {j.id for j in s.objects})
            need((o.shape,o.colour)==(copy.shape,copy.colour),'wrong copy')
        elif op=='swap':
            other=node(s,y)
            need((o.x,o.y)==(other.x,other.y) and (node(a,y).x,node(a,y).y)==(old.x,old.y),'wrong swap')
        elif op in ('below','above','leftof','rightof','row','column'):at(o,op,node(a,y))
        elif op in ('up','down','left','right','bottom-row'):
            at(o,dict(up='above',down='below',left='leftof',right='rightof').get(op,'below'),old)
            if op=='bottom-row':need(o.y==node(a,y).y==node(a,z).y,'misaligned row')
        elif op=='at':need((o.x,o.y)==(int(args['x']),int(args['y'])),'coordinates')
        elif op=='dimensions':need(dimensions(o)[:2]==(int(args['w']),int(args['h'])),'dimensions')
        elif op in ('grow','shrink','colour','colour-both','colour-bigger','smaller-colour','bigger-colour'):
            if 'colour' in op:need(o.colour==c.lower(),'wrong colour')
            if op=='colour-both':need(node(a,y).colour==c.lower(),'second colour')
            if op not in ('colour','colour-both'):
                scale=SIZES[o.size]-SIZES[old.size]
                need(scale<0 if op in ('shrink','smaller-colour') else scale>0,'scale')
        else:raise ValueError(op)
    return True
