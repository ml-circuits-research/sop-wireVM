"""Judge the state after executing free runs. Neither the labels nor the following customer turn is in Request."""
from collections import defaultdict
import sys,time
from play import *

def visible(session):
    return session.scene.objects,session.scene.bars

def effect(session):
    return (visible(session),session.focus,session.pending,dict((a,b) for a,b,_ in session.names))

def speech(calls):
    return [w.get('choice') for w in calls if w.type=='tool.dialog-reply']

def record(index,before,gold,expected,predicted,row):
    after=predicted.session
    target=parse(row['calls'])
    utterance=speech(target)
    edit=visible(gold)!=visible(expected)
    need=bool(expected.pending)
    family=speech(predicted.calls)
    same=effect(after)==effect(expected)
    approved=not predicted.error and bool(predicted.response.strip())
    if utterance:
        message=family==utterance
    elif edit or need:
        message=not family
    else:
        # Includes inspect, export, count, help, selection, names, and other read-only tools.
        message=predicted.response==row['response']
    ok=approved and same and message
    addresses={w.id for w in (*PUBLIC,*parse(row['state']),*parse(row['input']))}
    follows=any(ref not in addresses for w in target for _,ref in w.refs())
    metrics=dict(success=ok,refusal=bool(predicted.error),empty=not bool(predicted.response.strip()))
    if edit:
        metrics['board']=approved and visible(after)==visible(expected)
    else:
        metrics['unwanted']=visible(after)!=visible(before)
    if need:
        metrics['clarified']=approved and expected.pending==after.pending and visible(after)==visible(before)
    if utterance:
        metrics['speech']=approved and family==utterance
    if len(target)>1:
        metrics['multiple']=ok
        metrics['depends' if follows else 'independent']=ok
    if row['source'].startswith('webmeet'):
        metrics['webmeet']=ok
    if any(w.type in ('tool.dialog-name','tool.dialog-recall') for w in target):
        metrics['names']=ok
    return dict(i=index,source=row['source'],session=row['session'],turn=row['turn'],text=row['text'],
                program=predicted.raw or single(predicted.calls),reply=predicted.response,error=predicted.error,
                target=row['calls'],metrics=metrics)

def totals(rows):
    counts=defaultdict(list)
    for row in rows:
        for k,v in row['metrics'].items():
            counts[k].append(v)
    return {k:[sum(vs),len(vs)] for k,vs in counts.items()}

def run(m,split,batch):
    groups=list(episodes((split,)))
    state=[restore(group[0]['state']) for group in groups]
    gold=state.copy()
    history=[() for _ in groups]
    success=[True]*len(groups)
    result=[]
    start=time.monotonic()
    for n in range(max(map(len,groups))):
        indices=[i for i,g in enumerate(groups) if len(g)>n]
        indices.sort(key=lambda i:len(groups[i][n]['syntax'])+len(scene_text(state[i])))
        for j in range(0,len(indices),batch):
            ids=indices[j:j+batch]
            xs=[Request(state[i],groups[i][n]['text'],groups[i][n]['syntax'],history[i]) for i in ids]
            for i,y in zip(ids,m.run(xs),strict=True):
                row=groups[i][n]
                expected,_=replay(gold[i],row)
                rec=record(i,state[i],gold[i],expected,y,row)
                success[i]&=rec['metrics']['success']
                if n+1==len(groups[i]):
                    rec['metrics']['complete']=success[i]
                    if n:
                        rec['metrics']['longer']=success[i]
                result.append(rec)
                gold[i]=expected
                state[i]=y.session
                history[i]+=((row['text'],y.response),)
            if j%(batch*20)==0:
                print(len(result),'turns',round(time.monotonic()-start,1),'s',flush=True)
    result.sort(key=lambda r:(r['i'],int(r['turn'])))
    assert len(result)==specification()['counts'][split+'.turns']
    return result,time.monotonic()-start

def panel(m,batch):
    import wording_test,course
    readings=json.loads((Path(os.environ['NX'])/'inputs.json').read_text())
    tasks=wording_test.test()
    states=[Session.start(Canvas.initial(t.nodes)) for t in tasks]
    history=[() for _ in tasks]
    rows=[dict(i=i,style=t.style,log=[],metrics={'all_steps':True}) for i,t in enumerate(tasks)]
    def ask(user):
        ids=list(user)
        for k in range(0,len(ids),batch):
            group=ids[k:k+batch]
            xs=[Request(states[i],user[i],readings[user[i]],history[i]) for i in group]
            for i,y in zip(group,m.run(xs),strict=True):
                history[i]+=((user[i],y.response),)
                states[i]=y.session
                rows[i]['log'].append(dict(text=user[i],program=y.raw or single(y.calls),reply=y.response,error=y.error))
    for n in range(max(len(t.turns) for t in tasks)):
        instructions={i:t.turns[n] for i,t in enumerate(tasks) if n<len(t.turns)}
        before=states.copy()
        ask({i:step['text'] for i,step in instructions.items()})
        replies={}
        for i,step in instructions.items():
            if 'question' not in step:
                continue
            s=states[i]
            valid=False
            if s.pending and s.pending[0]==step['question'] and visible(s)==visible(before[i]) and not rows[i]['log'][-1]['error']:
                field,anchor,options=s.pending
                if field=='which':
                    valid=len(options)>1 and any(s.scene.get(k).label in step['change'][1:3] for k in options)
                else:
                    valid=bool(anchor) and s.scene.get(anchor).label==step['change'][1]
            if valid:
                replies[i]=step['reply']
            rows[i]['metrics']['asked']=valid
        ask(replies)
        for i,step in instructions.items():
            s=states[i]
            expected=course.expected(tasks[i],n+1)
            # Original panel predates XY coordinates. Require original spacing and no extra chart.
            extensions={k:Figure(**o,x=j*320 if o['kind']=='node' else 0) for j,(k,o) in enumerate(expected.items())}
            exact=visible(s)==(tuple(extensions.values()),())
            last=rows[i]['log'][-1]
            correct=exact and not s.pending and not last['error'] and ('question' not in step or i in replies)
            rows[i]['metrics']['all_steps']&=correct
            rows[i]['metrics']['terminal_board']=exact
            if step['change'][0]=='stop':
                rows[i]['metrics']['no_edit']=visible(s)==visible(before[i])
    return rows

def evaluate(mode,m,split,batch):
    data,seconds=run(m,split,batch)
    file=mode+'-'+split
    (WORK/(file+'.json')).write_text(json.dumps(data,ensure_ascii=False))
    report=dict(model=mode,partition=split,manifest=fingerprint(),seconds=seconds,counts=totals(data))
    print(report,flush=True)
    if split=='test':
        records=panel(m,batch)
        (WORK/(file+'-wording.json')).write_text(json.dumps(records,ensure_ascii=False))
        report['wording']=totals(records)
        print(report['wording'])
    (WORK/(file+'-report.json')).write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    mode,split=sys.argv[1:3]
    m=Gemma() if mode=='toolLLM' else Wires(mode,sys.argv[3] if len(sys.argv)>3 else 'cpu')
    evaluate(mode,m,split,64 if mode=='toolLLM' else 96)
