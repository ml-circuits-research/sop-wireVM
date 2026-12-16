"""Drawing TWires and their typed observation boundary. No private target reaches a session."""
from dataclasses import dataclass,replace
from hashlib import sha256
from itertools import permutations
from functools import lru_cache

from .. import schema
from ..vm import VM,Refused
from ..sop import Wire,parse,REF,ATOM,STR
from ..twires import register
from .dialogue import turn
from .drawing_scene import CAT,Scene,ROOT
from .drawing_check import issues
from .drawing_svg import render
from .dialogue_space import pieces

PATH=ROOT/'schemas/tools/drawing.sop'
NAMES=schema.add_file(PATH)
TARGETS={(w.get('of'),w.get('key')):w.get('to') for w in parse(PATH.read_text()) if w.type=='core.slot'}
PREFIX='tool.draw-'


@dataclass(frozen=True)
class Move:
    op:str
    values:tuple

    @property
    def args(self):
        return dict(self.values)

    @property
    def key(self):
        return self.op+'('+','.join(f'{k}={v}' for k,v in self.values)+')'


def move(op,**kw):
    return Move(op,tuple(kw.items()))


@dataclass(frozen=True)
class Frame:
    scene:Scene
    messages:tuple
    found:tuple|None=None
    question:str=''
    history:tuple=()

    def answer(self,text,sop):
        return replace(self,messages=(*self.messages,(text,sop)))


@dataclass(frozen=True)
class Transition:
    frame:Frame
    message:str
    calls:tuple
    status:str
    svg:str=''
    error:str=''


@lru_cache(16384)
def words(sop):
    return [(w.id,k,v) for w in parse(sop or '') for k,v in w.strings()]


def literals(frame):
    return [v for _,s in frame.messages for _,_,v in words(s)]


def named(frame):
    terms={v.casefold() for v in literals(frame)}
    return [o for o in frame.scene.objects if o.label and o.label.casefold() in terms]


def menu(frame):
    """Offer both orientations for all visible nodes, regardless of the search result."""
    if not all(s for _,s in frame.messages):
        return (move('stop'),)
    objects=frame.scene.objects
    nodes=[o for o in objects if o.kind=='node']
    links=[o for o in objects if o.kind=='edge']
    known=named(frame)
    seen={o.label.casefold() for o in objects}
    # Only the editor's uniqueness constraint excludes an otherwise possible label.
    names={v for v in literals(frame) if v.casefold() not in seen}
    declared={x.casefold() for x in literals(frame)}
    shades=declared & CAT['colour'].keys()
    options={move('stop')}
    if frame.found is None:
        options.update(move('find',query=x) for x in shades)
    if not frame.question:
        options.update(move('ask',problem=q) for q in CAT['question'])
    for a,b in permutations(nodes,2):
        options.add(move('arrow',**{'from':a.id},to=b.id))
    selected=tuple(o.id for o in known if o.kind=='node')
    for label in names:
        options.add(move('node',name=label))
        if len(selected)>1:
            options.add(move('group',members=selected,name=label))
        for link in links:
            options.add(move('set',target=link.id,property='label',value=label))
    for o in known:
        for label in names:
            options.add(move('rename',target=o.id,name=label))
        options.add(move('remove',target=o.id))
        if o.kind=='group':
            options.add(move('ungroup',target=o.id))
        for shade in shades:
            options.add(move('set',target=o.id,property='colour',value=shade))
            if o.kind!='edge':
                options.add(move('set',target=o.id,property='background',value=shade))
        if o.kind=='node':
            for link in links:
                if link.start!=o.id:
                    options.add(move('redirect',edge=link.id,to=o.id))
            for value in CAT['size']:
                if value!=o.size:
                    options.add(move('set',target=o.id,property='size',value=value))
            for position in declared & CAT['position'].keys():
                options.add(move('move',target=o.id,position=position))
        for prop in CAT['property']:
            if prop in CAT and prop!='colour' and prop!='size':
                for value in declared & CAT[prop].keys():
                    options.add(move('set',target=o.id,property=prop,value=value))
    # No ordering signal about which query matched.
    return tuple(sorted(options,key=lambda c:sha256(c.key.encode()).digest()))


class DrawingVM(VM):
    def run_drawing(self, call):
        return execute(self, call)

    def check(self,call):
        why=super().check(call)
        if why or call.type not in NAMES:
            return why
        slots=schema.PARAMS[call.type]
        if len(call.slots)!=len(slots):
            return 'unexpected arguments'
        for key,_ in slots:
            ref=call.get(key)
            actual=self.wmem[ref].type
            expected=TARGETS[call.type,key]
            if expected=='draw.object' and actual in OBJECT_TYPES:
                continue
            if expected!=actual:
                return 'incompatible drawing reference'
        return None

    def add(self,wtype,slots,origin):
        wire=Wire(self.new_id('d'),'draw.'+wtype,slots)
        self.into_wmem(wire,origin)
        return wire.id

    def observe(self,obj,origin):
        self.into_wmem(Wire(obj.id,'draw.'+obj.kind,[('id',STR,obj.id),('label',STR,obj.label)]),origin)

    def param(self,op,key,value):
        wanted=TARGETS[PREFIX+op,key]
        if wanted in OBJECT_TYPES or wanted=='draw.object':
            return value
        source=self.source.get(str(value).casefold(),self.turn)
        if wanted=='draw.selection':
            return self.add('selection',[('source',REF,source)]+[('member',REF,k) for k in value],'request')
        if wanted=='draw.issue':
            return self.add('issue',[('source',REF,source),('field',STR,value)]+
                            [('candidate',REF,k) for k in self.matches],'request')
        return self.add('value',[('text',STR,value),('source',REF,source)],'request')

    def unpack(self,key):
        wire=self.wmem[key]
        if wire.type=='draw.selection':
            return tuple(wire.all('member'))
        if wire.type=='draw.issue':
            return wire.get('field')
        if wire.type=='draw.value':
            return wire.get('text')
        return wire.get('id')


OBJECT_TYPES=frozenset('draw.'+k for k in dict(node=1,group=1,edge=1))


def describe(scene,op,args,key):
    obj=scene.get(key) if op!='remove' and op!='ungroup' else None
    if op=='arrow' or op=='redirect':
        return f'{scene.get(obj.start).label} → {scene.get(obj.end).label}.'
    if op=='group':
        return obj.label+' now contains '+', '.join(scene.get(k).label for k in obj.members)+'.'
    if op=='node':
        return 'Added '+obj.label+'.'
    if op=='rename':
        return 'Renamed it to '+obj.label+'.'
    if op=='set':
        if args['property']=='label':
            return 'The label is now “'+obj.label+'”.'
        return f"{obj.label} · {args['property']} = {args['value']}."
    if op=='move':
        return 'Moved '+obj.label+'.'
    return 'Removed the group.' if op=='ungroup' else 'Removed the object.'


def execute(vm,call):
    op=call.type[len(PREFIX):]
    refs={k:v for k,v in call.refs()}
    def outcome(status,**fields):
        slots=[('by',REF,call.id),('revision',REF,vm.revision),('status',ATOM,status)]
        for k,values in fields.items():
            slots.extend((k,STR if k=='issue' else REF,v) for v in values)
        vm.status=status
        return vm.add('outcome',slots,call.id)
    if op=='render':
        if refs['revision']!=vm.revision:
            raise Refused('stale revision')
        vm.svg=render(vm.scene)
        return [vm.add('svg',[('by',REF,call.id),('revision',REF,vm.revision),
                    ('digest',STR,sha256(vm.svg.encode()).hexdigest())],call.id)]
    if op=='check':
        image=vm.wmem[refs['image']]
        if image.get('revision')!=vm.revision or image.get('digest')!=sha256(vm.svg.encode()).hexdigest():
            raise Refused('image mismatch')
        vm.errors=issues(vm.svg)
        return [outcome('invalid' if vm.errors else 'valid',issue=vm.errors)]
    args={k:vm.unpack(v) for k,v in refs.items()}
    if op=='find':
        vm.matches=vm.scene.find(args['query'])
        vm.message=', '.join(vm.scene.get(k).label for k in vm.matches)
        state='missing' if not vm.matches else 'found' if len(vm.matches)==1 else 'ambiguous'
        return [outcome(state,object=vm.matches)]
    if op=='ask':
        question=args['problem']
        vm.message=CAT['question'][question]
        if question=='which' and vm.matches:
            vm.message+=' '+' or '.join(vm.scene.get(k).label for k in vm.matches)+'?'
        return [outcome('ambiguous' if question=='which' else 'missing',problem=[refs['problem']])]
    vm.scene,item=vm.scene.edit(op,args)
    vm.message=describe(vm.scene,op,args,item)
    vm.revision=vm.add('revision',[('number',ATOM,str(vm.scene.revision)),('by',REF,call.id)],call.id)
    observed=[]
    if item not in vm.wmem:
        vm.observe(vm.scene.get(item),call.id)
        observed.append(item)
    return [vm.revision,*observed,outcome('changed',object=[item])]


for name in NAMES:
    register(name,None,lambda vm,call: vm.run_drawing(call),tier=3)


def apply(frame,choice):
    """All writes are staged on immutable objects until the actual SVG passes."""
    op=choice.op
    if op=='stop':
        return Transition(frame,'I couldn’t determine the edit.',(),'stop')
    vm=DrawingVM()
    vm.scene=frame.scene
    vm.matches=frame.found or ()
    vm.source={}
    for i,(_,sop) in enumerate(frame.messages):
        wires=turn(sop,2*i,'user')
        vm.turn=wires[0].id
        for w in wires:
            vm.into_wmem(w,'problem')
            vm.source.update({v.casefold():w.id for _,v in w.strings()})
    for o in frame.scene.objects:
        vm.observe(o,'context')
    vm.revision=vm.add('revision',[('number',ATOM,str(vm.scene.revision))],'context')
    try:
        args={k:vm.param(op,k,v) for k,v in choice.values}
        vm.step(vm.call(PREFIX+op,**args))
        if op=='find':
            new=replace(frame,found=vm.matches)
        elif op=='ask':
            new=replace(frame,question=choice.args['problem'])
        else:
            image,=vm.step(vm.call(PREFIX+'render',revision=vm.revision))
            vm.step(vm.call(PREFIX+'check',image=image))
            if vm.errors:
                return Transition(frame,'I couldn’t place that edit safely.',tuple(map(str,vm.trace)),
                                  'invalid',error=' | '.join(vm.errors))
            new=replace(frame,scene=vm.scene)
        return Transition(new,vm.message,tuple(map(str,vm.trace)),vm.status,getattr(vm,'svg',''))
    except Refused as exc:
        return Transition(frame,'I couldn’t apply that change.',tuple(map(str,vm.trace)),'conflict',error=str(exc))
