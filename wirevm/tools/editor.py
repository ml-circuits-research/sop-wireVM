"""One transaction per turn, with typed arguments from the public scene, KB and reader."""
from .session_client import State, attributes, context, perception, sentences, wire, canvas, pending
from . import runtime
import os

from .. import schema
from ..sop import Wire, REF, parse
from ..twires import register
from ..vm import VM, Refused
from .drawing import NAMES as BASE, TARGETS, OBJECT_TYPES
from .editor_scene import Canvas, BOOK, ROOT, PUBLIC, V2, DIALOGUE
from . import conversation

DOMAINS = {(w.get('of'),w.get('key')): frozenset(w.all('target'))
           for w in parse((ROOT/'worlds/editor/domains.sop').read_text())}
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


class Session(State):
    def begin(self, syntax, *, svg_version=2, literal_parts=None):
        return Editor(self,syntax,svg_version,literal_parts=literal_parts)


class Editor(VM):
    """The immutable parent session changes only when finish() succeeds."""
    def __init__(self, session, syntax, svg_version=2, *, literal_parts=None):
        self.svg_version = svg_version
        super().__init__(capacity=runtime.LIMITS['workingWires'])
        self.before = session
        self.syntax = syntax
        self.scene,self.focus,self.pending = session.scene,session.focus,session.pending
        self.world,self.names = session.world,session.names
        self.revision = 'rev'
        self.matches = ()
        self.response = ''
        self.reply_syntax = ''
        self.checked = None
        self.history = ''
        self.svg = ''
        if literal_parts is None:
            literal_parts = os.environ.get('WIREVM_EDITOR_LITERAL_PARTS')=='1'
        self.parts = literal_parts
        data = session._handle.call('begin',sentences=sentences(syntax),parts=literal_parts,
                                    lexicon=runtime.lexicon(session.role_types))
        self._tx = runtime.Handle(data['id'])
        self.messages = tuple(map(wire,data['inputs']))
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
            if not self.trace or self.origin[key]!=self.trace[-1].id or self.wmem[key].type not in DOMAINS[call.type,'answer']:
                return 'halt needs the last answer'
            if self.revision!='rev' and (self.checked!=self.revision or self.trace[-1].type!='tool.draw-check'):
                return 'unchecked change'
        # Keep wire shape and host bookkeeping here. The portable VM owns
        # all editor preconditions, referent checks and state changes.
        if any(kind!=REF for _,kind,_ in call.slots):
            return 'expected reference'
        return None

    def fork(self):
        other = self.before.begin(self.syntax,svg_version=self.svg_version,literal_parts=self.parts)
        for w in self.trace:
            other.step(Wire(w.id,w.type,w.slots.copy()))
        return other

    def step(self,call):
        result = super().step(call)
        self.events.extend([call,*(self.wmem[k] for k in result)])
        return result

    def run_drawing(self,call):
        data = self._tx.call('step',call=dict(type=call.type,args=dict(call.refs()),room=self.room()))
        first,*made=map(wire,data['events'])
        if first!=call:
            raise RuntimeError('Node returned a different operation')
        for w in made:
            if not self.into_wmem(w,call.id):
                raise RuntimeError('Node reused an observation ID')
        self.revision,self.response = data['revision'],data['response']
        self.reply_syntax,self.svg = data['reply'],data['svg']
        self.scene,self.focus = canvas(data['scene']),data['focus']
        self.names,self.pending = tuple(map(tuple,data['names'])),pending(data)
        self.world = conversation.World.projected(data)
        if call.type=='tool.draw-check':
            self.checked=self.revision
        return [w.id for w in made]

    def finish(self):
        if not self.halted:
            raise Refused('missing halt')
        return Session.attach(self._tx.call('finish'),self.before.role_types)


def run(vm,call):
    return vm.run_drawing(call)


for tool in NEW:
    register(tool,None,run,tier=3)
