"""First consequential error. Targets are evaluated only after autonomous play."""
from collections import Counter
import csv
import json
from episodes import WORK, HERE
from outcome import target
from transfer_metrics import MODEL, important
from verify_dialogues import read, measure
from wirevm.tools.intervention import Kind


def failure(tables,e,m,t):
    if m['clean']:
        return 'clean'
    visible=e.visible(0)
    for i,row in enumerate(t['track']):
        labels=[target(tables,e,visible,c) for c,_ in row['menu']]
        missing=set(e.required)-visible.keys()
        q=row['ask']
        if (q and q.kind==Kind.REQUEST and not row['other'] and not row['repeat']
            and row['feedback'] and set(q.fields)<=missing and q.service==e.name[0]):
            # The reply can be supplied at this point only by the simulator.
            from context import respond
            _,facts,_=respond(e,q)
            visible.update(facts)
            continue
        if t['verdict']=='budget' and i==len(t['track'])-1:
            return 'budget'
        if 'result' in labels:
            return 'declined_read' if not q and not row['op'] else 'missed_read'
        if 'gain' in labels:
            return 'declined_question' if not q and not row['op'] else 'missed_question'
        if not any(c.method==e.name for c,_ in row['menu']):
            return 'no_method'
        if missing:
            return 'no_question'
        if any(c.method==e.name and not c.field for c,_ in row['menu']):
            return 'arguments'
        return 'incomplete'
    raise AssertionError('no error location')


def diagnose(rows,tables):
    return dict(Counter(failure(tables,e,m[MODEL],t[MODEL]) for e,m,t in rows))


def opinions(key, rows):
    with (WORK/(key+'-opinions.csv')).open() as f:
        panel=list(csv.DictReader(f))
    result=dict(preferences=dict(Counter(v['decision'] for v in panel)))
    if key=='transfer':
        scores={e.uid:m for e,m,_ in rows}
        result['repeat_agreement']=dict(Counter(
            ('actual' if scores[v['dialogue']][k]['repeated'] else 'absent')+'_'+
            str(sum(v[arm+'_issue'+str(i)]=='repeat' for i in (1,2)))
            for v in panel for arm,k in (('old','current'),('control',MODEL))))
    return result


if __name__=='__main__':
    result={}
    for split in ('dev','test'):
        tables,rows,_=read(split)
        subset=rows if split=='dev' else [r for r in rows if important(r[0])]
        result[split]={key:diagnose([r for r in subset if (len(r[0].turns)==1)==complete],tables)
                       for key,complete in [('complete',True),('clarification',False)]}
    result['pilot_judge']=opinions('pilot',rows)
    result['transfer_judge']=opinions('transfer',rows)
    print(result)
    (HERE/'obstacles.json').write_text(json.dumps(result,indent=2)+'\n')
