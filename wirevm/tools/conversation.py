"""Session graph tools. All meaning assignments are calls made by the policy."""
from dataclasses import dataclass, replace
from ..sop import Wire, STR, ATOM, REF
from ..vm import Refused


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
                self.topic,self.waiting)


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
    if world.waiting:
        yield Wire('open','talk.pending',list(zip(('subject','category','field'),[STR]*3,world.waiting)))


def pronouns(key):
    base,*roles=key.split('/')
    if not roles:
        return ('you','your','are','') if base=='user' else ('I','my','am','')
    phrase='your' if base=='user' else 'my'
    for i,role in enumerate(roles):
        phrase+=('’s ' if i else ' ')+role
    return phrase,phrase+'’s','is','es'


def perform(vm,call,answer):
    op=call.type.removeprefix('tool.dialog-')
    args={k:vm.wmem[v] for k,v in call.refs()}
    world=vm.world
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
        if '/' in role or parent in ('?','*'):
            raise Refused('relation requires one identifiable parent')
        key=parent+'/'+role
        if key in links:category=links[key][0]
        return [entity(key,category)]
    if op=='find':
        match=evidence('mention').casefold()
        candidates=[k for (k,p),f in facts.items() if p=='name' and f.positive and f.value.casefold()==match]
        if len(candidates)==1:
            key,=candidates
            return [entity(key,links[key][0])]
        return [entity('*' if candidates else '?','unknown')]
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
        owner_text={'user':'Yours','assistant':'Mine'}.get(owner,pronouns(owner)[1].capitalize())
        return finding(key,'parent','known',owner_text,links[key][1])
    if op=='report':
        result=args['finding']
        status=result.get('status')
        if status=='ambiguous':return answer('Which one do you mean?','question')
        if status=='unknown':return answer('I don’t know that yet.')
        if status=='yes':return answer('Yes.')
        if status=='no':return answer('No.')
        if status!='known':raise Refused('not an answer')
        return answer(result.get('content')+'.')

    slot=args['address']
    subject=vm.wmem[slot.get('subject')]
    key,category=subject.get('key'),subject.get('category')
    pred=vm.wmem[slot.get('field')]
    field=pred.get('name')
    old=facts.get((key,field))
    if op in ('read','test'):
        if key=='*':return finding(key,field,'ambiguous')
        if old is None:return finding(key,field,'unknown')
        vm.world=replace(world,topic=key)
        if op=='test':
            same=old.value.casefold()==evidence('value').casefold()
            if not same:
                # One preference, hobby or occupation is not evidence against another.
                prior=any(f.subject==key and f.field==field and f.value.casefold()==evidence('value').casefold()
                          for f in world.journal)
                if not old.positive or (not prior and field not in ('name','age','city')):
                    return finding(key,field,'unknown')
            return finding(key,field,'yes' if same and old.positive else 'no',turn=old.turn)
        if not old.positive:return finding(key,field,'unknown')
        return finding(key,field,'known',old.value,old.turn)
    if key in ('?','*'):
        raise Refused('ambiguous or unknown subject')
    who,whose,be,es=pronouns(key)
    if op=='ask':
        if old and old.positive:raise Refused('already known')
        vm.world=replace(world,waiting=(key,category,field))
        return answer(pred.get('question').format(who=who,whose=whose,be=be,es=es),'question')
    if op not in ('write','correct','deny'):raise Refused('invalid fact operation')
    value=evidence('value')
    if op=='correct' and old is None:
        raise Refused('correction requires an earlier statement')
    if (op=='write' and old and old.positive and old.value.casefold()!=value.casefold()
            and field not in ('feeling','activity','place')):
        return answer('That differs from what I have. Is it a correction?','question')
    if old and old.positive and old.value.casefold()==value.casefold() and op=='write':
        vm.world=replace(world,topic=key)
        return answer('I remember that.')
    fact=Fact(key,category,field,value,vm.before.index,vm.wmem['user'].get('speaker'),op!='deny')
    waiting=world.waiting if world.waiting!=(key,category,field) else ()
    vm.world=World((*world.journal,fact),key,waiting)
    if field=='name':
        vm.names=tuple((k,v,n) for k,v,n in vm.names if k!=key)
        current=vm.world.current().get((key,field))
        if current and current.positive:vm.names+=((key,current.value,current.turn),)
    status={'write':'introduced','deny':'denied','correct':'updated'}[op]
    record=finding(key,field,status,value,fact.turn)
    if op=='deny':return [*record,*answer('Thanks for clarifying.')]
    line=pred.get('confirm').format(who=who,whose=whose,value=value,be=be,s='s' if es else '',
                                    article='an' if value[:1].casefold() in 'aeiou' else 'a')
    return [*record,*answer(('Thanks for the correction. ' if op=='correct' else '')+line[0].upper()+line[1:])]
