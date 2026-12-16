"""Grounded conversation tools. The learned policy chooses both the operation and its argument."""
import csv
from itertools import groupby
from functools import lru_cache

from .. import schema, parse, Refused
from ..sop import Wire, STR, REF
from ..twires import register
from .dialogue import ROOT, emit, draft
from .feeling import observations, aggregate, SCOPE
from .ontology import Inference, Ambiguous, OutsideFragment
from .toolvss import ToolVM, NAMES as OLD_NAMES

CONTRACT=ROOT/'schemas/tools/conversation.sop'
TOOLS=schema.add_file(CONTRACT)
TYPES={w.get('of'):w.get('to') for w in parse(CONTRACT.read_text()) if w.type=='core.slot'
       and w.get('of').startswith('tool.')}
NAMES=sorted(set(OLD_NAMES).difference({'tool.options','tool.pick'}).union(TOOLS))
with (ROOT/'worlds/dialogue/frames.csv').open() as f:
    FRAMES={r['id']:r['pattern'] for r in csv.DictReader(f)}
with (ROOT/'worlds/dialogue/verdict.csv').open() as f:
    SURFACES={r['meaning']:r['text'] for r in csv.DictReader(f)}


class ConversationVM(ToolVM):
    def check(self,call):
        error=super().check(call)
        if error or call.type not in TYPES:
            return error
        src=self.wmem[call.get('source')]
        if src.type!=TYPES[call.type]:
            return 'wrong input type'
        expected=self.trace[-1].id if self.trace else 'problem'
        if self.origin[src.id]!=expected:
            return 'expected the latest result'
        return None

    def candidates(self,names):
        # All conversation operations have a single typed reference.
        pools={}
        for i,w in self.wmem.items():
            pools.setdefault(w.type,[]).append(i)
        from .dialogue import TYPES as dtypes
        from .route import types as rtypes
        out=[]
        for name in names:
            if name=='tool.halt':
                if self.proof.get('output'):
                    out.append((name,dict(answer=self.proof['output'][0])))
                continue
            typ=TYPES.get(name) or dtypes.get(name) or rtypes.get(name)
            for i in pools.get(typ,[]):
                if not self.check(self.call(name,source=i)):
                    out.append((name,dict(source=i)))
        return out


def members(vm,src):
    return [vm.wmem[i] for i in src.all('member')]


def assess(vm,call,src):
    items=observations(members(vm,src))
    definite=[x for x in items if x['sign']!='unknown']
    sign=aggregate(items)
    owner=definite[0]['owner'] if definite else 'unknown'
    state=items[0]['reason'] if len(items)==1 else 'multiple'
    vm.proof['affect']=items
    if vm.kb.get('mask_cues'):
        sign,owner,state='unknown','unknown','masked'
    cue=emit(vm,call,'cue',sign=sign,owner=owner,state=state)
    result=[cue]
    for i,group in enumerate(sorted(vm.kb['phrases'])):
        wid='intent'+str(i)
        vm.into_wmem(Wire(wid,'dialog.intent',[('group',STR,group),('cue',REF,cue)]),call.id)
        result.append(wid)
    return result


def present(vm,call,src):
    return draft(vm,call,src.get('group'))


def topic_variants(noun):
    word=noun.get('head','')
    if (not word.isalpha() or len(word)<3 or word.casefold() in SCOPE['pronouns']
            or len(noun.all('head'))!=1):
        return
    deps=noun.all('dependent')
    for frame,pattern in FRAMES.items():
        if frame=='repeat':
            if len(deps)!=1 or deps[0].lower() not in SCOPE['indefinite']|{'the'}:
                continue
            value=deps[0].capitalize()+' '+word
        else:
            value=word
        yield frame,pattern.format(value)


def topics(vm,call,src):
    result=[]
    seen=set()
    for w in members(vm,src):
        if w.type!='syntax.nominal':
            continue
        for frame,text in topic_variants(w):
            if text in seen:
                continue
            seen.add(text)
            wid='topic'+str(len(result))
            vm.into_wmem(Wire(wid,'dialog.topic',[('frame',STR,frame),('noun',REF,w.id)]),call.id)
            result.append(wid)
    if not result:
        raise Refused('no nominal focus')
    return result


def expand(vm,call,src):
    noun=vm.wmem[src.get('noun')]
    text=dict(topic_variants(noun))[src.get('frame')]
    vm.proof['source']=(noun.id,noun.get('head'))
    return [emit(vm,call,'ready',group='follow',text=text)]


@lru_cache(maxsize=1)
def reasoner():
    return Inference()


def clauses(graph,header):
    # IDs preserve the caller's sentence namespace. Never split a compound syntax circuit.
    wires=[graph[i] for i in header.all('member')]
    return [list(group) for _,group in groupby(wires,lambda w:w.id.rsplit('.',1)[0])]


def reason(vm,src):
    engine=reasoner()
    current=clauses(vm.wmem,src)
    if not current:
        return dict(status='unsupported')
    question=current[-1]
    prior=[]
    for turn in sorted((w for w in vm.ctxt.values() if w.type=='dialog.turn' and w.get('speaker')=='user'
                        and int(w.get('index'))<int(src.get('index'))),key=lambda w:int(w.get('index'))):
        for sentence in clauses(vm.ctxt,turn):
            if any(w.type=='syntax.clause' and w.get('form')=='declarative' for w in sentence):
                prior.append(sentence)
    if not any(w.get('form')=='interrogative' for w in question):
        try:
            for i,circuit in enumerate(current):
                engine.lift(circuit,'p'+str(i),False)
        except (Ambiguous,OutsideFragment):
            return dict(status='unsupported')
        return dict(status='asserted',sources=[[w.id for w in row] for row in current])
    # Keep all assertions including explicit denials. A failed projection blocks a proof.
    result=engine.ask(prior+current[:-1],question)
    if result.get('status')=='supported' and len(result.get('bindings',()))>1:
        result=dict(result,status='multiple')
    return result


def infer(vm,call,src):
    result=reason(vm,src)
    vm.proof['reasoning']=result
    names=result.get('bindings',[])
    fields=dict(status=result['status'],mode='binding' if names else 'verdict')
    if result['status']=='supported' and len(names)==1:
        fields['answer']=names[0]
    return [emit(vm,call,'finding',**fields)]


def answer(vm,call,src):
    status=src.get('status')
    if call.type=='tool.ack':
        if status!='asserted':
            raise Refused('no new assertion')
        return draft(vm,call,'confirm')
    if call.type=='tool.answer':
        proof=vm.proof.get('reasoning',{})
        if status not in ('supported','refuted') or not proof.get('proofs'):
            raise Refused('no unique verified conclusion')
    elif status not in ('unknown','unsupported','conflict','ambiguous','multiple'):
        raise Refused('unexpected abstention')
    text=src.get('answer')+'.' if src.get('answer') else SURFACES[status]
    return [emit(vm,call,'ready',group='inference',text=text)]


def execute(vm,call):
    return OPERATIONS[call.type](vm,call,vm.wmem[call.get('source')])


OPERATIONS={'tool.infer':infer,'tool.answer':answer,'tool.withhold':answer,'tool.ack':answer,
            'tool.assess':assess,'tool.present':present,'tool.topics':topics,'tool.expand':expand}
assert set(TOOLS)==set(OPERATIONS)
for name in TOOLS:
    register(name,None,execute,tier=3)
