"""One transaction per turn, with typed arguments from the public scene, KB and reader."""
from dataclasses import dataclass, field, replace
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

from functools import lru_cache
import os

from .. import schema
from ..sop import Wire, REF, STR, ATOM, parse, serialize
from ..twires import register
from ..vm import Refused
from .dialogue import turn
from .drawing_scene import CAT
from .drawing import DrawingVM, NAMES as BASE, TARGETS, OBJECT_TYPES
from .editor_scene import Canvas, BOOK, ROOT, PUBLIC, dimensions, V2, DIALOGUE
from . import conversation
from .editor_svg import render, check

PATH = ROOT/'schemas/tools/editor.sop'
NEW = schema.add_file(PATH)
TYPES = TARGETS | {(w.get('of'),w.get('key')): w.get('to') for w in parse(PATH.read_text())
                   if w.type=='core.slot'}
if V2:
    extra = ROOT/'schemas/tools/gestures.sop'
    NEW += schema.add_file(extra)
    TYPES.update({(w.get('of'),w.get('key')): w.get('to') for w in parse(extra.read_text())
                  if w.type=='core.slot'})
if os.environ.get('WIREVM_EDITOR_STATE')=='1':
    completion = ROOT/'schemas/tools/completion.sop'
    NEW += schema.add_file(completion)
    TYPES.update({(w.get('of'),w.get('key')): w.get('to') for w in parse(completion.read_text())
                  if w.type=='core.slot'})
DIALOGUE_TOOLS = set()
if DIALOGUE:
    graph_contract = ROOT/'schemas/tools/conversation.sop'
    DIALOGUE_TOOLS = set(schema.add_file(graph_contract))
    if 'talk-reference' in BOOK:
        reference_contract = ROOT/'schemas/tools/references.sop'
        DIALOGUE_TOOLS.update(schema.add_file(reference_contract))
        TYPES.update({(w.get('of'),w.get('key')): w.get('to') for w in parse(reference_contract.read_text())
                      if w.type=='core.slot'})
    DIALOGUE_TOOLS.difference_update(BOOK['talk-replacement'])
    NEW = [t for t in NEW if t not in BOOK['talk-replacement']] + sorted(DIALOGUE_TOOLS)
    TYPES.update({(w.get('of'),w.get('key')): w.get('to') for w in parse(graph_contract.read_text())
                  if w.type=='core.slot'})
ALLOWED = frozenset([*BASE,*NEW,'tool.halt'])
REPLIES = {}
for phrase in parse((ROOT/'worlds/editor/replies.sop').read_text()):
    entry = dict(phrase.strings())
    REPLIES.setdefault(entry['group'],[]).append(entry)
USER = 'user'
BOT = 'assistant'
VALID = 'valid'


@dataclass(frozen=True)
class Session:
    scene: Canvas
    initial: Canvas
    focus: str = ''
    back: tuple = ()
    forward: tuple = ()
    pending: tuple = ()
    names: tuple = ()
    last: str = ''
    index: int = 0
    world: conversation.World = conversation.World()
    # A read-only, application-supplied ontology. Never part of the model input or the transcript.
    role_types: Mapping[str,str] | None = field(default=None,repr=False,compare=False)

    @classmethod
    def start(cls, scene=None):
        scene = scene or Canvas()
        return cls(scene,scene)

    def begin(self, syntax, *, svg_version=2, literal_parts=None):
        return Editor(self,syntax,svg_version,literal_parts=literal_parts)


def attributes(item, revision):
    slots = [('object',REF,item.id),('revision',REF,revision),('label',STR,item.label)]
    for name in CAT['property']:
        if name=='label':
            continue
        slots.append(('fill' if name=='background' else name,STR,getattr(item,name)))
    w,h,_ = dimensions(item) if item.kind=='node' else (0,0,0)
    for k,v in dict(x=item.x,y=item.y,width=w,height=h).items():
        slots.append((k,ATOM,str(v)))
    if item.font:
        slots.append(('font',ATOM,str(item.font)))
    if item.kind=='edge':
        if item.tail is not None:
            slots.append(('tail',ATOM,str(item.tail)))
        if item.tip is not None:
            slots.append(('tip',ATOM,str(item.tip)))
        if item.route:
            slots.append(('route',STR,item.route))
        slots += [('from',REF,item.start),('to',REF,item.end)]
    slots += [('member',REF,k) for k in item.members]
    return slots


def context(s):
    yield Wire('rev','draw.revision',[('number',ATOM,str(s.scene.revision))])
    for o in s.scene.objects:
        yield Wire(o.id,'draw.'+o.kind,[('id',STR,o.id),('label',STR,o.label)])
        yield Wire('view.'+o.id,'draw.view',attributes(o,'rev'))
    if s.focus:
        yield Wire('focus','draw.focus',[('object',REF,s.focus)])
    yield Wire('history','draw.history',[('undo',ATOM,str(len(s.back))),('redo',ATOM,str(len(s.forward))),
                                         ('last',STR,s.last)])
    if s.pending:
        field,anchor,ids = s.pending
        slots = [('field',STR,field)]
        if anchor:
            slots.append(('anchor',REF,anchor))
        yield Wire('pending','draw.pending',slots+[('candidate',REF,k) for k in ids])
    for i,(key,v) in enumerate(s.scene.bars):
        yield Wire('bar'+str(i),'draw.bar',[('label',STR,key),('amount',ATOM,str(v))])
    if DIALOGUE:
        yield from conversation.context(s.world)
    for i,(owner,v,n) in enumerate(s.names if not DIALOGUE else ()):
        yield Wire('memory'+str(i),'draw.memory',[('owner',STR,owner),('value',STR,v),('turn',ATOM,str(n))])


def perception(syntax, index, *, literal_parts=False):
    """Lift every literal independently of the desired action. Repeated values retain separate sources."""
    messages = []
    for i,sentence in enumerate(syntax.split(' || ')):
        if not sentence.strip():
            raise Refused('missing reading')
        wires = parse(sentence)
        if len({w.id for w in wires})!=len(wires) or any(not w.type.startswith('syntax.') for w in wires):
            raise Refused('invalid reading')
        messages.extend(turn(sentence, i, 'user')[1:])
    user = Wire('user','dialog.turn',[('speaker',ATOM,USER),('listener',ATOM,BOT),
                                     ('index',ATOM,str(index))]+[('member',REF,w.id) for w in messages])
    yield user
    yield from messages
    # The handle is determined by the literal alone. All competing sources are preserved.
    sources = {}
    for w in messages:
        values = [v for _,v in w.strings()]
        # A reader may place several tokens into one field. Keep both the whole
        # string and individual spans, including their original sign and source.
        if literal_parts:
            for original in tuple(values):
                for part in original.split():
                    value=part.strip('.,;:!?()[]{}"‘’“”')
                    if value:values.append(value)
        if w.type=='syntax.nominal' and w.all('dependent'):
            values.append(' '.join(w.all('dependent')+[w.get('head')]))
        for v in values:
            sources.setdefault(v,dict())[w.id] = None
    for v,ids in sorted(sources.items()):
        key = ''.join(chr(b) if chr(b).isascii() and chr(b).isalnum() else f'_{b:02x}' for b in v.encode())
        if len(ids)>1:
            source = 'evidence.'+key
            yield Wire(source,'draw.evidence',[('turn',REF,USER)]+[('source',REF,k) for k in ids])
        else:
            source, = ids
        yield Wire('literal.'+key,'draw.value',[('text',STR,v),('source',REF,source)])
    for k in BOOK['issue']:
        yield Wire('issue.'+k,'draw.issue',[('source',REF,USER),('field',STR,k)])


def describe(o):
    if o.kind=='node':
        return f'{o.label} ({o.shape}, {o.colour}, {o.size}, x={o.x}, y={o.y})'
    return o.kind+' '+(o.label or o.id)


class Editor(DrawingVM):
    """The immutable parent session changes only when finish() succeeds."""
    def __init__(self, session, syntax, svg_version=2, *, literal_parts=None):
        self.svg_version = svg_version
        super().__init__(capacity=4096)
        self.before = session
        self.scene = session.scene
        self.focus = session.focus
        self.pending = session.pending
        self.names = session.names
        self.world = session.world
        self.revision = 'rev'
        self.matches = ()
        self.response = ''
        self.reply_syntax = ''
        self.checked = None
        self.history = ''
        self.svg = ''
        if literal_parts is None:
            literal_parts = os.environ.get('WIREVM_EDITOR_LITERAL_PARTS')=='1'
        self.messages = tuple(perception(syntax,session.index,literal_parts=literal_parts))
        self.state = tuple(context(session))
        self.events = []
        for origin,wires in [('kb',PUBLIC),('context',self.state),('problem',self.messages)]:
            for w in wires:
                if not self.into_wmem(w,origin):
                    raise Refused('duplicate input wire')

    def check(self, call):
        if call.type not in ALLOWED:
            return 'not an editor tool'
        why = super().check(call)
        if why:
            return why
        expected = schema.PARAMS[call.type]
        if sorted(k for k,_ in expected)!=sorted(k for k,_,_ in call.slots):
            return 'wrong argument set'
        if call.type=='tool.halt':
            key = call.get('answer')
            if not self.trace or self.origin[key]!=self.trace[-1].id or self.wmem[key].type!='draw.result' and self.wmem[key].type!='draw.outcome':
                return 'halt needs the last answer'
            if self.revision!='rev' and (self.checked!=self.revision or self.trace[-1].type!='tool.draw-check'):
                return 'unchecked change'
        for k,kind,r in call.slots:
            if kind!=REF:
                return 'expected reference'
            if call.type=='tool.halt':
                continue
            target = TYPES[call.type,k]
            actual = self.wmem[r].type
            if target!=actual and not (target=='draw.object' and actual in OBJECT_TYPES):
                return 'incorrect reference type'
            if actual in OBJECT_TYPES and not any(o.id==r for o in self.scene.objects):
                return 'stale handle'
            if k=='distance' and self.origin[r]!='problem':
                return 'distance requires supplied evidence'
            if actual=='draw.revision' and r!=self.revision:
                return 'stale revision'
            if actual=='dialog.turn' and r!='user':
                return 'wrong turn'
        return None

    def fork(self):
        from copy import copy
        other = copy(self)
        for k,value in vars(self).items():
            if isinstance(value,(dict,list)):
                setattr(other,k,copy(value))
        return other

    def step(self, call):
        # Store calls and observations in causal order, never as one input to a first decision.
        before = self.__dict__.copy()
        try:
            result = super().step(call)
        except Refused:
            # VM.step already restored working memory and counters. Roll back document state too.
            for k,value in before.items():
                if not isinstance(value,(dict,list)):
                    setattr(self,k,value)
            raise
        self.events.extend([call,*(self.wmem[k] for k in result)])
        return result

    def run_drawing(self,call):
        op = call.type.split('-',1)[1]
        refs = dict(call.refs())
        def answer(text, status='answer', objects=(), removed=()):
            if not text:
                raise Refused('empty answer')
            self.response = text
            slots = [('by',REF,call.id),('revision',REF,self.revision),('status',ATOM,status),('text',STR,text)]
            slots += [('object',REF,k) for k in objects]+[('removed',STR,k) for k in removed]
            return [self.add('result',slots,call.id)]
        if call.type in DIALOGUE_TOOLS:
            return conversation.perform(self,call,answer)
        if op=='help' or op=='examples':
            items = BOOK['example' if op=='examples' else 'help']
            return answer(' / '.join(k+' — '+v.replace('|',' → ') for k,v in items.items()))
        if op=='cancel':
            self.pending = ()
            return answer('I left the drawing unchanged.','unchanged')
        if op=='reply':
            act = self.wmem[refs['choice']].get('group')
            entry = REPLIES[act][(self.before.index//2)%len(REPLIES[act])]
            self.reply_syntax = entry['syntax']
            reply = turn(self.reply_syntax,self.before.index+1,'assistant')
            for w in reply:
                w.id = 'reply.'+w.id
                w.slots = [(k,t,'reply.'+v if t==REF else v) for k,t,v in w.slots]
            for w in reply:
                if not self.into_wmem(w,call.id):
                    raise Refused('duplicate assistant turn')
            result = answer(entry['text'])
            self.wmem[result[0]].slots.append(('utterance',REF,reply[0].id))
            return [*(w.id for w in reply),*result]
        if op=='name' or op=='recall':
            owner = self.unpack(refs['owner']).casefold()
            if op=='name':
                name = self.unpack(refs['name'])
                if self.origin[refs['name']]!='problem':
                    raise Refused('missing name evidence')
                self.names = tuple(x for x in self.names if x[0]!=owner)+((owner,name,self.before.index),)
                rec = self.add('memory',[('owner',STR,owner),('value',STR,name),
                              ('turn',ATOM,str(self.before.index))],call.id)
                return [rec,*answer('I’ll remember '+name+'.')]
            value = next((v for o,v,_ in self.names if o==owner),None)
            if not value:
                return answer('I don’t know that name yet.','question')
            return answer(value+'.')
        if op=='render' or op=='export':
            self.svg = render(self.scene,self.svg_version)
            image = self.add('svg',[('by',REF,call.id),('revision',REF,self.revision),
                        ('digest',STR,sha256(self.svg.encode()).hexdigest())],call.id)
            return [image]
        if op=='check':
            image = self.wmem[refs['image']]
            if image.get('revision')!=self.revision or image.get('digest')!=sha256(self.svg.encode()).hexdigest():
                raise Refused('stale image')
            errors = check(self.svg,self.scene)
            if errors:
                raise Refused(', '.join(errors))
            self.checked = self.revision
            if not self.response:
                self.response = 'SVG ready.'
            return [self.add('outcome',[('by',REF,call.id),('revision',REF,self.revision),('status',ATOM,VALID)],call.id)]
        if op=='all':
            nodes = self.scene.nodes()
            if len(nodes)<2:
                raise Refused('not enough nodes')
            return [self.add('selection',[('source',REF,call.id)]+[('member',REF,n.id) for n in nodes],call.id)]
        if op=='pair' or op=='include':
            members = (refs['first'],refs['second']) if op=='pair' else (*self.unpack(refs['selection']),refs['member'])
            if len(members)!=len(set(members)):
                raise Refused('duplicate selection')
            return [self.add('selection',[('source',REF,call.id)]+[('member',REF,k) for k in members],call.id)]
        if op=='find':
            self.matches = tuple(k for k in self.scene.find(self.unpack(refs['query'])) if self.scene.get(k).kind=='node')
            kind = 'missing' if not self.matches else 'found' if len(self.matches)==1 else 'ambiguous'
            self.response = ', '.join(self.scene.get(k).label for k in self.matches) or 'No match.'
            return [self.add('outcome',[('by',REF,call.id),('revision',REF,self.revision),('status',ATOM,kind)]
                             +[('object',REF,k) for k in self.matches],call.id)]
        if op=='ask' or op=='ask-link':
            field = self.unpack(refs['problem'])
            anchor = refs.get('anchor','')
            self.pending = (field,anchor,self.matches)
            question = BOOK['issue'][field]
            if (field=='which' and self.matches) or (anchor and len(self.matches)>1):
                question = 'Which one, '+' or '.join(self.scene.get(k).label for k in self.matches)+'?'
            slots = [('field',STR,field)]+([('anchor',REF,anchor)] if anchor else [])
            slots += [('candidate',REF,k) for k in self.matches]
            return [self.add('pending',slots,call.id),*answer(question,'question')]
        if op=='select':
            self.focus = refs['target']
            return [self.add('focus',[('object',REF,self.focus)],call.id),*answer('Selected '+describe(self.scene.get(self.focus))+'.')]
        if op=='count':
            kind = self.unpack(refs['kind'])
            if kind not in BOOK['category']:
                raise Refused('unknown kind')
            items = [o.id for o in self.scene.objects if kind=='object' or o.kind==kind
                     or kind=='box' and o.kind=='node' and BOOK['primitives'][o.shape]=='box']
            return answer(str(len(items))+'.',objects=items)
        if op=='explain':
            return answer(self.before.last or 'No change yet.')
        if op=='inventory' or op=='inspect':
            items = self.scene.objects if op=='inventory' else (self.scene.get(refs['target']),)
            lines = []
            for o in items:
                line = describe(o)
                if o.kind=='edge':
                    line += ' '+self.scene.get(o.start).label+' → '+self.scene.get(o.end).label
                elif o.kind=='group':
                    line += ' ('+', '.join(self.scene.get(k).label for k in o.members)+')'
                else:
                    line += ''.join(' → '+self.scene.get(e.end).label for e in self.scene.objects if e.start==o.id)
                    line += ''.join(' ← '+self.scene.get(e.start).label for e in self.scene.objects if e.end==o.id)
                lines.append(line)
            if op=='inventory':
                lines.extend(f'{name} = {v:g}' for name,v in self.scene.bars)
            return answer(' / '.join(lines) or 'The board is empty.',objects=[o.id for o in items])
        if op=='complete-link':
            if not self.pending:
                raise Refused('no open link')
            field,anchor,candidates=self.pending
            choice=refs['choice']
            if not anchor or (field!='from' and field!='to'):
                raise Refused('missing direction or anchor')
            if len(candidates)>1 and choice not in candidates:
                raise Refused('not one of the proposed nodes')
            refs={field:choice,'to' if field=='from' else 'from':anchor}
            op='arrow'
        return self.edit(call,op,refs,answer)

    def edit(self,call,op,refs,answer):
        old = self.scene
        if self.history:
            raise Refused('history operation must be a separate turn')
        if op=='undo' or op=='redo' or op=='reset':
            if self.revision!='rev':
                raise Refused('history operation must be first')
            if op=='reset':
                restored,focus = self.before.initial,''
            else:
                stack = self.before.back if op=='undo' else self.before.forward
                if not stack:
                    raise Refused('empty history')
                restored,focus = stack[-1]
            self.history = op
            new = replace(restored,serial=max(old.serial,restored.serial),revision=old.revision+1)
        else:
            args = {k:self.unpack(r) for k,r in refs.items() if k!='revision'}
            if op=='bar' and any(self.origin[v]!='problem' for v in refs.values()):
                raise Refused('chart needs explicit evidence')
            new,focus = old.edit(op,args)
        seen = {o.id for o in new.objects}
        removed = [o.id for o in old.objects if o.id not in seen]
        self.scene = new
        self.focus = focus if focus in seen else ''
        self.pending = ()
        self.matches = ()
        self.revision = self.add('revision',[('number',ATOM,str(new.revision)),('by',REF,call.id)],call.id)
        out = [self.revision]
        for obj in new.objects:
            if obj.id not in self.wmem:
                self.observe(obj,call.id)
                out.append(obj.id)
            if obj not in old.objects:
                out.append(self.add('view',attributes(obj,self.revision),call.id))
        if self.focus:
            out.append(self.add('focus',[('object',REF,self.focus)],call.id))
        if op=='bar':
            out.append(self.add('bar',[('label',STR,args['label']),('amount',ATOM,str(dict(new.bars)[args['label']]))],call.id))
        label = self.scene.get(self.focus).label if self.focus else ''
        return [*out,*answer(op+(' '+label if label else '')+'.','changed',
                             [self.focus] if self.focus else [],removed)]

    def finish(self):
        if not self.halted:
            raise Refused('missing halt')
        s = self.before
        back,forward = s.back,s.forward
        old = (s.scene,s.focus)
        if self.history=='undo':
            back,forward = back[:-1],(*forward,old)
        elif self.history=='redo':
            back,forward = (*back,old),forward[:-1]
        elif self.revision!='rev':
            back,forward = (*back,old),()
        last = s.last
        if self.revision!='rev':
            last = ' '.join(w.get('text') for w in self.events if w.type=='draw.result' and w.get('status')=='changed')
        return Session(self.scene,s.initial,self.focus,back,forward,self.pending,self.names,last,s.index+2,self.world,s.role_types)


def run(vm,call):
    return vm.run_drawing(call)


for tool in NEW:
    register(tool,None,run,tier=3)
