"""Session graph tools. All meaning assignments are calls made by the policy."""
from dataclasses import dataclass, replace
from typing import NamedTuple
from ..sop import Wire, STR, ATOM, REF
from ..vm import Refused
from .editor_scene import BOOK


@dataclass(frozen=True)
class Fact:
    subject: str
    category: str
    field: str
    value: str
    turn: int
    speaker: str
    positive: bool


@dataclass(frozen=True)
class World:
    journal: tuple = ()
    topic: str = ''
    waiting: tuple = ()
    clarification: tuple = ()

    def current(self):
        """A negative statement removes only what it contradicts."""
        facts={}
        for entry in self.journal:
            k=(entry.subject,entry.field)
            old=facts.get(k)
            if (entry.positive or old is None or not old.positive
                    or old.value.casefold()==entry.value.casefold()):
                facts[k]=entry
        return facts

    def links(self):
        # A mention in a question does not establish existence.
        return {f.subject:(f.category,f.turn) for f in self.journal if f.positive}

    def view(self):
        return (tuple(sorted((k,f.value,f.positive,f.category) for k,f in self.current().items())),
                self.topic,self.waiting,self.clarification)


def context(world):
    for i,(key,(category,n)) in enumerate(world.links().items()):
        if '/' in key:
            parent,role=key.rsplit('/',1)
            yield Wire(f'link{i}','talk.relation',[('parent',STR,parent),('role',STR,role),
                       ('target',STR,key),('category',STR,category),('turn',ATOM,str(n))])
    for i,f in enumerate(world.current().values()):
        yield Wire(f'fact{i}','talk.fact',[('subject',STR,f.subject),('category',STR,f.category),
                   ('field',STR,f.field),('content',STR,f.value),('turn',ATOM,str(f.turn)),
                   ('speaker',STR,f.speaker),('polarity',STR,'positive' if f.positive else 'negative')])
    if world.topic:
        yield Wire('topic','talk.topic',[('target',STR,world.topic)])
    if world.clarification:
        field,keys=world.clarification
        yield Wire('clarification','talk.clarification',[('field',STR,field)]+[('candidate',STR,k) for k in keys])
    if world.waiting:
        yield Wire('open','talk.pending',[('subject',STR,world.waiting[0]),
                     ('category',STR,world.waiting[1]),('field',STR,world.waiting[2])])


class Binding(NamedTuple):
    key: str
    category: str
    basis: str
    candidates: tuple
    source_turn: int | None


def resolve(world,mention,turn):
    """Resolve before consulting any requested property. The result can be a set or be empty."""
    profile=BOOK['talk-reference'].get(mention.casefold())
    if not profile:raise Refused('not a supported pronoun')
    if profile=='speaker' or profile=='listener':
        return Binding(turn.get(profile),'person',profile,(),int(turn.get('index')))
    links=world.links()
    types=profile.split()
    candidates=tuple(k for k,(kind,_) in links.items() if '/' in k and kind in types)
    if not candidates:return Binding('?','unknown','missing',(),None)
    key=world.topic
    if len(candidates)==1:
        key=candidates[0]
        basis='unique'
    elif key in candidates and sum(links[k][1]==links[key][1] for k in candidates)==1:
        # Two entities introduced together have equal priority even if one write was last.
        basis='topic'
    else:
        return Binding('*','unknown','ambiguous',candidates,None)
    kind,n=links[key]
    return Binding(key,kind,basis,candidates,n)


def pronouns(key):
    base,*roles=key.split('/')
    forms=BOOK['talk-person'][base].split('|')
    if not roles:return forms
    phrase=forms[1]
    for i,role in enumerate(roles):
        phrase+=('’s ' if i else ' ')+role
    return BOOK['talk-person']['third'].format(subject=phrase).split('|')


def perform(vm,call,answer):
    op=call.type.removeprefix('tool.dialog-')
    args={k:vm.wmem[v] for k,v in call.refs()}
    world=vm.world
    responses=BOOK['talk-report']
    facts=world.current()
    links=world.links()

    def emit(kind,slots):
        wire=Wire(vm.new_id('d'),'talk.'+kind,slots)
        if not vm.into_wmem(wire,call.id):
            raise Refused('duplicate observation')
        return wire.id

    def evidence(k):
        w=args[k]
        if vm.origin[w.id]!='problem' or not w.get('text','').strip():
            raise Refused('value needs evidence in this message')
        return w.get('text').strip()

    def entity(key,category):
        return emit('entity',[('key',STR,key),('category',STR,category)])

    def address(person,predicate):
        return emit('address',[('subject',REF,person),('field',REF,predicate)])

    def finding(key,field,status,value=None,turn=None):
        slots=[('subject',STR,key),('field',STR,field),('status',STR,status)]
        if value is not None:slots.append(('content',STR,value))
        if turn is not None:slots.append(('turn',ATOM,str(turn)))
        return [emit('finding',slots)]

    if op=='relate':
        parent=args['parent'].get('key')
        role=evidence('role').casefold()
        category=args['kind'].get('name')
        if '/' in role or parent=='?' or parent=='*':
            raise Refused('relation requires one identifiable parent')
        key=parent+'/'+role
        if key in links:
            category=links[key][0]
        elif vm.before.role_types is not None:
            category=vm.before.role_types.get(role,category)
        return [entity(key,category)]
    if op=='find':
        match=evidence('mention').casefold()
        candidates=[k for (k,p),f in facts.items() if p=='name' and f.positive and f.value.casefold()==match]
        if len(candidates)==1:
            key,=candidates
            return [entity(key,links[key][0])]
        return [entity('*' if candidates else '?','unknown')]
    if op=='resolve':
        k,kind,basis,candidates,n=resolve(world,evidence('mention'),vm.wmem['user'])
        person=entity(k,kind)
        slots=[('entity',REF,person),('mention',REF,args['mention'].id),('basis',STR,basis)]
        slots.extend(('candidate',STR,c) for c in candidates)
        if n is not None:slots.append(('turn',ATOM,str(n)))
        return [person,emit('binding',slots)]
    if op=='pick':
        if not world.clarification:raise Refused('no open reference')
        field,keys=world.clarification
        choice=evidence('choice').casefold()
        matches=[]
        for key in keys:
            named=facts.get((key,'name'))
            if key.rsplit('/',1)[-1]==choice or (named and named.positive and named.value.casefold()==choice):
                matches.append(key)
        if len(matches)!=1:raise Refused('choice does not identify one candidate')
        key,=matches
        person=entity(key,links[key][0])
        return [person,address(person,'field.'+field)]
    if op=='resume':
        key=world.topic or '?'
        return [entity(key,links.get(key,('unknown',))[0])]
    if op=='pending':
        if not world.waiting:raise Refused('no pending fact')
        subject,category,field=world.waiting
        person=entity(subject,category)
        return [person,address(person,'field.'+field)]
    if op=='field':
        return [address(args['subject'].id,args['field'].id)]
    if op=='owner':
        key=args['subject'].get('key')
        if key not in links or '/' not in key:
            return finding(key,'parent','ambiguous' if key=='*' else 'unknown')
        owner=key.rsplit('/',1)[0]
        name=facts.get((owner,'name'))
        if name and name.positive:
            return finding(key,'parent','known',name.value,name.turn)
        owner_text=pronouns(owner)[4]
        return finding(key,'parent','known',owner_text,links[key][1])
    if op=='report':
        result=args['finding']
        status=result.get('status')
        if status=='ambiguous':return answer(responses['ambiguous'],'question')
        if status=='unknown':return answer(responses['unknown'])
        if status=='yes':return answer(responses['yes'])
        if status=='no':return answer(responses['no'])
        if status!='known':raise Refused('not an answer')
        return answer(result.get('content')+'.')

    slot=args['address']
    subject=vm.wmem[slot.get('subject')]
    key,category=subject.get('key'),subject.get('category')
    pred=vm.wmem[slot.get('field')]
    field=pred.get('name')
    old=facts.get((key,field))
    if op=='read' or op=='test':
        if key=='*':
            if op=='read':
                binding=next((w for w in vm.events if w.type=='talk.binding' and w.get('entity')==subject.id),None)
                if binding:
                    vm.world=replace(world,clarification=(field,tuple(binding.all('candidate'))))
            return finding(key,field,'ambiguous')
        if world.clarification and field==world.clarification[0] and key in world.clarification[1]:
            world=replace(world,clarification=())
            vm.world=world
        if old is None:return finding(key,field,'unknown')
        vm.world=replace(world,topic=key)
        if op=='test':
            same=old.value.casefold()==evidence('value').casefold()
            if not same:
                # One preference, hobby or occupation is not evidence against another.
                prior=any(f.subject==key and f.field==field and f.value.casefold()==evidence('value').casefold()
                          for f in world.journal)
                if not old.positive or (not prior and field not in BOOK['talk-unique']):
                    return finding(key,field,'unknown')
            return finding(key,field,'yes' if same and old.positive else 'no',turn=old.turn)
        if not old.positive:return finding(key,field,'unknown')
        return finding(key,field,'known',old.value,old.turn)
    if key=='?' or key=='*':
        raise Refused('ambiguous or unknown subject')
    who,whose,be,es,_=pronouns(key)
    if op=='ask':
        if old and old.positive:raise Refused('already known')
        vm.world=replace(world,waiting=(key,category,field))
        return answer(pred.get('question').format(who=who,whose=whose,be=be,es=es),'question')
    if op not in BOOK['talk-statement']:raise Refused('invalid fact operation')
    value=evidence('value')
    if op=='correct' and old is None:
        raise Refused('correction requires an earlier statement')
    if (op=='write' and old and old.positive and old.value.casefold()!=value.casefold()
            and field not in BOOK['talk-changeable']):
        return answer(responses['conflict'],'question')
    if old and old.positive and old.value.casefold()==value.casefold() and op=='write':
        vm.world=replace(world,topic=key)
        return answer(responses['repeat'])
    fact=Fact(key,category,field,value,vm.before.index,vm.wmem['user'].get('speaker'),op!='deny')
    waiting=world.waiting if world.waiting!=(key,category,field) else ()
    vm.world=replace(world,journal=(*world.journal,fact),topic=key,waiting=waiting)
    if field=='name':
        vm.names=tuple((k,v,n) for k,v,n in vm.names if k!=key)
        current=vm.world.current().get((key,field))
        if current and current.positive:vm.names+=((key,current.value,current.turn),)
    status=BOOK['talk-statement'][op]
    record=finding(key,field,status,value,fact.turn)
    if op=='deny':return [*record,*answer(responses['denied'])]
    line=pred.get('confirm').format(who=who,whose=whose,value=value,be=be,s='s' if es else '',
                                    article='an' if value[:1].casefold() in 'aeiou' else 'a')
    return [*record,*answer((responses['correct']+' ' if op=='correct' else '')+line[0].upper()+line[1:])]
