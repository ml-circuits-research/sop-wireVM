"""Exercise the provider using real syntax. No model choices enter this control."""
from shared import *
from wirevm.teach.contracts import inspect_contract,execute
from wirevm.tools.editor import DIALOGUE_TOOLS
import subprocess,sys

def check():
    assert DIALOGUE
    report=inspect_contract(['schemas/tools/conversation.sop']+(['schemas/tools/references.sop'] if REFERENCES else []),names=sorted(DIALOGUE_TOOLS))
    assert DIALOGUE_TOOLS=={k for k,v in report.items() if v['action']}
    sentences=['Select Blue.', 'My friend is called Ada.', 'Ada lives in Rome.',
               'Where does Ada live?', 'Does Ada live in Berlin?', 'Actually, Ada lives in Berlin.',
               'Where does she live?', 'Make it orange.', 'My meeting is on Monday.',
               'When is my meeting?', 'My manager is called Ada.', 'Where does Ada live?',
               'I have a new project.', 'Atlas.', 'What is the name of my project?']
    fixture=HERE/'dialogue'/'control.csv.gz'
    if '--fixture' in sys.argv:
        with gzip.open(fixture,'rt') as f:rows=list(csv.DictReader(f))
        assert [q['text'] for q in rows]==sentences
        readings=[q['syntax'] for q in rows]
    else:
        reader=Readings('rvss')
        readings=reader.read(sentences)
        if '--keep' in sys.argv:
            buf=io.StringIO()
            writer=csv.writer(buf,lineterminator='\n')
            writer.writerow(['reader','text','syntax'])
            for text,syntax in zip(sentences,readings):
                writer.writerow([reader.cache_key,text,' || '.join(single(parse(p)) for p in syntax.split(' || '))])
            fixture.write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
    state=Session.start(Canvas.initial([('Blue','grey'),('Test','grey')]))
    lines=[single(PUBLIC)]
    def turn(i,program,expect=None):
        nonlocal state
        prev=state
        vm=state.begin(readings[i])
        execute(vm,parse(program))
        state=close(vm)
        if i not in (0,7):
            assert (state.scene,state.focus)==(prev.scene,prev.focus)
        if expect:assert vm.response==expect,(sentences[i],vm.response)
        print(sentences[i],vm.response)
        lines.append(single((*vm.state,*vm.messages,*vm.events)))
    def act(op,**kw):
        return 'tool.dialog-'+op+' '+' '.join(k+'=$'+v for k,v in kw.items())
    def steps(*calls):
        return ' '.join(f'@t{i+1} {value}' for i,value in enumerate(calls))
    def relation(role,kind):
        return act('relate',parent='party.user',role='literal.'+role,kind='kind.'+kind)
    def prop(field):
        return act('field',subject='d1',field='field.'+field)
    def write(name,op='write'):
        return act(op,address='d2',value='literal.'+name)
    def query(first,k='city'):
        return steps(first,prop(k),act('read',address='d2'),act('report',finding='d3'))
    find=act('find',mention='literal.Ada')
    turn(0,steps('tool.draw-select target=$obj1'))
    turn(1,steps(relation('friend','person'),prop('name'),write('Ada')))
    turn(2,steps(find,prop('city'),write('Rome')))
    turn(3,query(find),'Rome.')
    turn(4,steps(find,prop('city'),write('Berlin','test'),act('report',finding='d3')),'No.')
    turn(5,steps(find,prop('city'),write('Berlin','correct')))
    turn(6,steps(act('resolve',mention='literal.she'),prop('city'),act('read',address='d3'),act('report',finding='d4')) if REFERENCES else query(act('resume',source='user')),'Berlin.')
    turn(7,steps('tool.draw-set target=$obj1 property=$p.colour value=$literal.orange'))
    turn(8,steps(relation('meeting','event'),prop('time'),write('Monday')))
    turn(9,query(relation('meeting','event'),'time'),'Monday.')
    turn(10,steps(relation('manager','person'),prop('name'),write('Ada')))
    turn(11,query(find),'Which one do you mean?')
    turn(12,steps(relation('project','activity'),prop('name'),act('ask',address='d2')))
    turn(13,steps(act('pending',source='user'),write('Atlas')))
    turn(14,query(relation('project','activity'),'name'),'Atlas.')
    assert not state.world.waiting and state.scene.objects[0].colour=='orange'
    assert len(state.world.journal)==6
    assert [f.value for f in state.world.journal if f.field=='city']==['Rome','Berlin']
    assert state.world.current()['user/friend','city'].turn==10
    # Missing values cannot be taken from a static palette or a different turn.
    bad=state.begin(readings[0])
    slot,=do(bad,'dialog-field',subject='party.user',field='field.name')
    try:do(bad,'dialog-write',address=slot,value='p.user')
    except Refused:pass
    else:raise AssertionError('accepted an unsupported personal fact')
    assert bad.world==state.world
    subprocess.run(['node',str(HERE/'validate.mjs')],input='\n'.join(lines)+'\n',text=True,check=True)

if __name__=='__main__':check()
