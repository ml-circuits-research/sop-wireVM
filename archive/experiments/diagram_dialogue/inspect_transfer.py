"""Post-hoc diagnosis on the supplemental WebMeet sample. No fitting, no rule changes."""
from collections import Counter
from functools import partial
import json
from measure import repair,Policy,Model,MODEL,WORK,HERE,run,load,expected,same
from wirevm.vm import Refused


def main():
    transfer,readings=load()
    actual=json.loads((WORK/'transfer.json').read_text())
    policy=Policy(Model.load(MODEL))
    counts=Counter()
    choices=Counter()
    attribution=Counter()
    by_phrase=Counter()
    valid_ignored=0
    correct_invalid=0
    final_present=0
    verbs=Counter()
    wrong_names=Counter()
    for (task,path,_),row in zip(transfer,actual,strict=True):
        assert task.uid==row['uid']
        text=task.turns[-1]['text']
        op=row['turns'][-1]
        verbs[task.family+'/'+op['op']]+=1
        if not row['success'] and 'name' in op['arguments']:
            wrong_names[op['arguments']['name']]+=1
        key='Thanks!' if text.endswith('Thanks!') else 'I appreciate it.' if text.endswith('I appreciate it.') else 'other'
        by_phrase[key+'/total']+=1
        by_phrase[key+'/correct']+=row['success']
        snapshot=[]
        def capture(t,i,f,options,pick):
            if i==len(t.turns)-1:
                snapshot.append((f,options,pick))
            return pick
        repeat=run(task,readings,policy,intervention=capture)
        assert repeat['success']==row['success'] and repeat['svg']==row['svg']
        f,options,pick=snapshot[-1]
        goal=expected(task)
        valid=[]
        for c in options:
            if c.op in ('find','ask','stop'):
                continue
            try:
                if same(f.scene.edit(c.op,c.args)[0],goal):
                    valid.append(c)
            except Refused:
                pass
        final_present+=bool(valid)
        if op['status']=='invalid' and pick in valid:
            correct_invalid+=1
        if not row['success']:
            if not valid:
                attribution['unavailable']+=1
            elif pick in valid:
                attribution['render']+=1
            elif any(c.op==pick.op for c in valid):
                attribution['arguments']+=1
            else:
                attribution['operation']+=1
        for which in ['operation','binding','ask','referent']:
            replay=run(task,readings,policy,intervention=partial(repair,which,policy))
            counts[which]+=replay['success']
    data=dict(complete_with_one_replacement=counts,complete_if_only_valid_semantics_rendered=sum(
        r['success'] for r in actual)+correct_invalid,failures=attribution,
        requested_and_final_action=verbs,requests_by_ending=by_phrase,wrong_name=wrong_names,
        correct_final_edit_in_menu=final_present)
    print(data)
    (HERE/'transfer-diagnostic.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    main()
