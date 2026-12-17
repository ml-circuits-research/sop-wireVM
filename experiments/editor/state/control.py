"""Invariance under transcript changes, and sensitivity to the actual open slot. No trained model."""
from shared import *
from wirevm.tools.editor_policy import Representation
from wirevm.tools.editor import perception
from wirevm.teach.contracts import inspect_contract
import sys
import subprocess

def fails(run,error):
    try:run()
    except error:return
    raise AssertionError('expected refusal')

def check():
    assert STATE
    assert inspect_contract(['schemas/tools/completion.sop'])['tool.draw-complete-link']['action']
    with gzip.open(HERE/'dialogue/control.csv.gz','rt') as f:readings=[row['syntax'] for row in csv.DictReader(f)]
    scene=Canvas.initial([('Blue','grey'),('Ada','blue'),('Atlas','blue'),('Elsewhere','red')])
    start=Session.start(scene)
    current=Session.open([('Same label','grey')])
    assert 'draw.layout' in current.dump()
    assert Session.load(current.buffer()).prompt('Hello')==current.prompt('Hello')
    if '--light' not in sys.argv:
        from gemma_data import tokenizer,encode
        codec=tokenizer()
    lines=[single(PUBLIC)]

    def finish(vm):
        state=close(vm)
        lines.append(single((*vm.state,*vm.messages,*vm.events)))
        loaded=Session.load(state.buffer(),role_types=state.role_types)
        assert loaded.dump()==state.dump() and loaded==state
        lines.append(' '.join(loaded.dump().splitlines()))
        state=loaded
        return state

    def inputs(s):
        vm=s.begin(readings[13])
        rep=Representation(vm.state,vm.messages)
        text=s.prompt('Atlas.',readings[13]) if '--light' in sys.argv else encode(codec,s,'Atlas.',readings[13])
        return single(vm.state),rep.features,text

    def ask(i,field):
        vm=start.begin(readings[i])
        do(vm,'ask-link',problem='issue.'+field,anchor='obj1')
        return finish(vm)

    # Two real readings with different literal evidence. Identical committed question.
    one,two=ask(1,'from'),ask(2,'from')
    other=ask(1,'to')
    assert one==two and inputs(one)==inputs(two)
    assert all(x!=y for x,y in zip(inputs(one),inputs(other)))
    vm=one.begin(readings[13])
    fails(lambda:Representation((*vm.state,*perception(readings[1],0)),vm.messages),ValueError)
    for s,ends in ((one,('obj3','obj1')),(other,('obj1','obj3'))):
        vm=s.begin(readings[13])
        do(vm,'complete-link',choice='obj3')
        result=finish(vm)
        edge=result.scene.get(result.focus)
        assert (edge.start,edge.end)==ends and not result.pending
        fails(lambda:do(result.begin(readings[13]),'complete-link',choice='obj3'),Refused)
    # Poison every old intermediate. Only the current request and the committed world may reach a policy.
    program='@t1 tool.draw-complete-link choice=$obj3'
    recipe=dict(initial_world=other.dump(),text='Atlas.',syntax=readings[13],calls=program,
        session='independent',turn='0',split='train',state='poison',input='poison',trace='poison')
    before,row=next(prepared([recipe]))
    assert before.dump()==other.dump() and row['calls']==program
    assert 'poison' not in row['state']+row['input']+row['trace']+scene_text(before)
    assert row['state']==single(context(before)) and 'draw.edge' in row['trace']
    assert 'draw.edge' not in row['state']
    fails(lambda:next(prepared([{**recipe,'response':'incorrect'}])),ValueError)
    if CIRCUITS:
        # Old view digests are deliberately excluded. Full effect hashes run independently.
        _,fresh=next(prepared([{**recipe,'state_sha256':'incorrect'}]))
        assert fresh['state_sha256']==row['state_sha256']
    else:
        fails(lambda:next(prepared([{**recipe,'state_sha256':'incorrect'}])),ValueError)
    # A refused later call leaves the session untouched.
    saved=before.dump()
    fails(lambda:simulate(before,{**recipe,'calls':program+' @t2 tool.draw-delete target=$obj999'}),ValueError)
    assert saved==before.dump()
    # Candidate membership, stale references and atomic failure.
    s=other.fixture(pending=('to','obj1',('obj2','obj3')))
    vm=s.begin(readings[13])
    fails(lambda:do(vm,'complete-link',choice='obj4'),Refused)
    assert vm.pending==s.pending and vm.scene==s.scene

    def open_slot(parent):
        vm=start.begin(readings[12])
        entity,=do(vm,'dialog-relate',parent=parent,role='literal.project',kind='kind.activity')
        slot,=do(vm,'dialog-field',subject=entity,field='field.name')
        do(vm,'dialog-ask',address=slot)
        return finish(vm)

    for parent in ('user','assistant'):
        s=open_slot('party.'+parent)
        vm=s.begin(readings[0])
        do(vm,'select',target='obj1')
        s=finish(vm)
        assert s.world.path(s.world.waiting[0])==parent+'/project' and s.world.waiting[1:]==('activity','name')
        vm=s.begin(readings[13])
        _,slot=do(vm,'dialog-pending',source='user')
        do(vm,'dialog-write',address=slot,value='literal.Atlas')
        s=finish(vm)
        assert not s.world.waiting
        f,=s.world.current().values()
        assert (s.world.path(f.subject),f.field,f.value,f.turn,f.speaker)==(parent+'/project','name','Atlas',4,'user')
        assert 'I have a new project' not in s.prompt('Atlas.')
        fails(lambda:do(s.begin(readings[13]),'dialog-pending',source='user'),Refused)
    # Retired facts remain in the ledger for auditing. They must not enter either model representation.
    vm=start.begin(readings[2])
    slot,=do(vm,'dialog-field',subject='party.user',field='field.city')
    do(vm,'dialog-write',address=slot,value='literal.Rome')
    vm=finish(vm).begin(readings[5])
    slot,=do(vm,'dialog-field',subject='party.user',field='field.city')
    do(vm,'dialog-correct',address=slot,value='literal.Berlin')
    s=finish(vm)
    assert len(s.world.journal)==2
    assert 'Rome' not in single(context(s)) and 'Rome' not in scene_text(s)
    assert inputs(s)==inputs(s.fixture(world=replace(s.world,journal=s.world.journal[-1:])))
    if REFERENCES:
        def fact(s,i,role,category,key,word):
            vm=s.begin(readings[i])
            entity,=do(vm,'dialog-relate',parent='party.user',role=literal(vm,role),kind='kind.'+category)
            slot,=do(vm,'dialog-field',subject=entity,field='field.'+key)
            do(vm,'dialog-write',address=slot,value=literal(vm,word))
            return finish(vm)

        def question(s,expected):
            vm=s.begin(readings[6])
            entity,reason=do(vm,'dialog-resolve',mention=literal(vm,'she'))
            assert s.world.path(vm.wmem[entity].get('key'))==expected
            slot,=do(vm,'dialog-field',subject=entity,field='field.city')
            result,=do(vm,'dialog-read',address=slot)
            do(vm,'dialog-report',finding=result)
            return finish(vm),vm.response

        def meeting(s):
            return fact(s,8,'meeting','event','time','Monday')

        assert question(meeting(start),'?')[1]=='I don’t know that yet.'
        # Only the tool looks up a role. No material from the ontology is an extra policy input.
        from types import MappingProxyType
        from wirevm.tools.role_types import CATEGORIES
        entries=parse(CATEGORIES.read_text())
        assert all(any(w.id=='kind.'+e.get('content') for w in PUBLIC) for e in entries)
        lines.append(single(entries))
        typed=replace(start,role_types=MappingProxyType({'friend':'person'}))
        assert inputs(start)==inputs(typed)
        misclassified=fact(replace(start,role_types=MappingProxyType({})),1,'friend','animal','name','Ada')
        classified=fact(typed,1,'friend','animal','name','Ada')
        assert question(meeting(misclassified),'?')[1]=='I don’t know that yet.'
        assert question(meeting(classified),'user/friend')[1]=='I don’t know that yet.'
        assert classified.role_types is typed.role_types
        # An existing identity has precedence over a later hint, even when reintroduced.
        again=fact(replace(classified,role_types=MappingProxyType({'friend':'animal'})),1,
                   'friend','animal','name','Ada')
        assert again.world.links()[again.world.topic][0]=='person'
        friend=fact(start,1,'friend','person','name','Ada')
        vm=friend.begin(readings[2])
        person,=do(vm,'dialog-find',mention=literal(vm,'Ada'))
        slot,=do(vm,'dialog-field',subject=person,field='field.city')
        do(vm,'dialog-write',address=slot,value=literal(vm,'Rome'))
        friend=finish(vm)
        assert question(meeting(friend),'user/friend')[1]=='Rome.'
        both=fact(friend,10,'manager','person','name','Ada')
        ambiguous,response=question(meeting(both),'*')
        assert response.endswith('?')
        assert ambiguous.world.clarification[0]=='city' and tuple(map(ambiguous.world.path,ambiguous.world.clarification[1]))==('user/friend','user/manager')
        # Knowing only one answer cannot decide which person the question was about.
        fails(lambda:do(ambiguous.begin(readings[1]),'dialog-pick',choice='literal.Ada'),Refused)
        vm=ambiguous.begin(readings[0])
        do(vm,'select',target='obj1')
        vm=finish(vm).begin(readings[1])
        _,slot=do(vm,'dialog-pick',choice='literal.friend')
        result,=do(vm,'dialog-read',address=slot)
        do(vm,'dialog-report',finding=result)
        final=finish(vm)
        assert not final.world.clarification and vm.response=='Rome.'
        fails(lambda:do(final.begin(readings[1]),'dialog-pick',choice='literal.friend'),Refused)
    subprocess.run(['node',str(HERE/'validate.mjs')],input='\n'.join(lines)+'\n',text=True,check=True)
    print('state-only input and tool bindings OK')

if __name__=='__main__':check()
