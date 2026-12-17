"""Exercise the scoring rule with deliberately changed programs. These are not model predictions."""
from dataclasses import replace
from compare import record, visible
from play import Request, verify
from shared import SPEC, V2, episodes, fingerprint, json, parse, replay, restore


def check():
    if not V2:
        raise RuntimeError('use WIREVM_EDITOR_VERSION=2')
    outcomes={}
    for episode in episodes(('test',)):
        row=episode[0]
        calls=parse(row['calls'])
        if len(calls)!=1:
            continue
        call=calls[0]
        op=call.type
        if op not in ('tool.draw-arrow','tool.draw-delete','tool.draw-help','tool.dialog-name') or op in outcomes:
            continue
        state=restore(row['state'])
        goal,_=replay(state,row)
        request=Request(state,row['text'],row['syntax'])
        def assess(y):
            return record(0,state,state,goal,y,row)['metrics']
        right=verify(request,row['calls'])
        assert assess(right)['success']
        if op=='tool.draw-arrow':
            a,b=call.get('from'),call.get('to')
            altered=row['calls'].replace('$'+a,'$swap').replace('$'+b,'$'+a).replace('$swap','$'+b)
            wrong=verify(request,altered)
            if wrong.error:
                continue
            assert visible(wrong.session)!=visible(goal)
            direction=assess(replace(wrong,response=right.response))
            assert direction['first_tool'] and direction['tool_sequence']
            assert not direction['tool_arguments'] and not direction['success']
            invalid=verify(request,row['calls'].replace('$'+a,'$missing'))
            refused=assess(invalid)
            assert invalid.error and refused['first_tool'] and not refused['tool_arguments']
            assert not assess(verify(request,'invalid'))['first_tool']
            assert not assess(replace(right,response=''))['success']
            assert not assess(replace(right,error='refused'))['success']
            reason='opposite direction despite correct confirmation, blank answer and refusal all fail'
        elif op=='tool.draw-delete':
            if state.scene.get(call.get('target')).kind!='edge':
                continue
            altered=row['calls'].replace(op,'tool.draw-remove')
            equivalent=assess(verify(request,altered))
            assert equivalent['success'] and equivalent['alternative_success'] and not equivalent['first_tool']
            reason='equivalent removal of the same edge passes'
        elif op=='tool.dialog-name':
            if call.get('owner')!='p.user':
                continue
            altered=row['calls'].replace('$p.user','$p.assistant')
            other=verify(request,altered)
            assert not other.error and visible(other.session)==visible(goal)
            assert not assess(replace(other,response=right.response))['success']
            reason='wrong name owner despite correct confirmation and board fails'
        else:
            assert not assess(replace(right,response='OK'))['success']
            assert not assess(replace(right,session=right.session.fixture(focus='obj1' if right.session.focus!='obj1' else '')))['success']
            reason='unrelated short answer and changed selection on a read-only request both fail'
        outcomes[op]=reason
        if len(outcomes)==4:
            break
    assert len(outcomes)==4
    folder=SPEC.parent/'comparison'
    folder.mkdir(exist_ok=True)
    (folder/'controls.json').write_text(json.dumps(dict(dataset=fingerprint(),checks=outcomes),indent=2)+'\n')
    print(outcomes)


if __name__=='__main__':
    check()
