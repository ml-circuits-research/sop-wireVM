"""Judge the state after executing free runs. Neither the labels nor the following customer turn is in Request."""
from collections import defaultdict
import sys,time
from play import *

def visible(session):
    return session.scene.objects,session.scene.bars

def effect(session):
    basic=(visible(session),session.focus,session.pending,dict((a,b) for a,b,_ in session.names))
    return (*basic,session.world.view()) if DIALOGUE else basic

def speech(calls):
    return [w.get('choice') for w in calls if w.type=='tool.dialog-reply']

def choice_metrics(target,predicted):
    # Compare proposed operations, including calls rejected by the executor. Never count the
    # automatic render, SVG check or halt that the host adds after semantic calls.
    try:
        proposed=parse(predicted.raw) if predicted.raw else predicted.calls
    except SopError:
        proposed=[]
    ops=predicted.attempts or tuple(w.type for w in proposed)
    wanted=tuple(w.type for w in target)
    def arguments(program):
        # Sort different keys, preserve the order of repeated values for the same key.
        return [(w.id,sorted(w.slots,key=lambda s:s[0])) for w in program]
    match=ops==wanted
    bound=match and arguments(target)==arguments(proposed)
    return ops,dict(first_tool=ops[:1]==wanted[:1],tool_sequence=match,tool_arguments=bound)


def record(index,before,gold,expected,predicted,row,origins=None):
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
    ops,choices=choice_metrics(target,predicted)
    metrics=dict(success=ok,refusal=bool(predicted.error),empty=not bool(predicted.response.strip()),**choices)
    metrics['alternative_success']=ok and not choices['tool_sequence']
    if not any(w.type=='tool.draw-clear' for w in target):
        metrics['unexpected_clear']='tool.draw-clear' in ops and not predicted.error
    if before.scene.objects and expected.scene.objects:
        metrics['unexpected_empty_board']=not bool(after.scene.objects)
    if len(target)>1:
        metrics['multi_first_tool']=choices['first_tool']
        metrics['multi_tool_sequence']=choices['tool_sequence']
        metrics['multi_tool_arguments']=choices['tool_arguments']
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
    if DIALOGUE:
        if 'field=$field.name' in row['calls']:metrics['names']=ok
        if 'tool.dialog-report ' in row['calls']:
            metrics['answered']=approved and normalized(predicted.response)==normalized(row['response'])
            metrics['unresolved']=bool(predicted.response.endswith('?'))
        if not any(w.type.startswith('tool.draw-') for w in target):
            metrics['unexpected_drawing']=visible(after)!=visible(before)
            metrics['unexpected_selection']=after.focus!=before.focus
        if all(w.type.startswith('tool.draw-') for w in target):
            metrics['unexpected_dialogue_change']=before.world!=after.world
        from grounding import score
        score(before,gold,expected,predicted,row,metrics,origins)
        if REFERENCES and ('tool.dialog-resolve ' in row['calls'] or 'tool.dialog-pick ' in row['calls']):
            # A coincidentally right name or generic clarification is not a verified reference.
            want=next(w for w in parse(row['trace']) if w.type=='dialog.subject')
            got=next((w for w in predicted.events if w.type=='dialog.subject'),None)
            kind='pick' if 'tool.dialog-pick ' in row['calls'] else 'resolve'
            matched=any(w.type=='tool.dialog-'+kind for w in predicted.calls)
            key=want.get('key')
            correct=bool(approved and got and key==got.get('key') and want.get('category')==got.get('category'))
            metrics[kind+'_called']=matched
            metrics[kind+'_entity']=correct
            if 'grounded' in metrics:
                proof=metrics['grounded'] and correct and expected.world.clarification==after.world.clarification
                metrics[kind+'_grounded']=proof
                if key=='*' or key=='?':
                    metrics['ambiguous_resolved' if key=='*' else 'missing_resolved']=proof
                    metrics['assertion_on_unresolved']=metrics['factual_answer_given']
            elif 'write_correct' in metrics:
                metrics['pronoun_write']=metrics['write_correct'] and correct
        if row['source'].startswith('talk-'):
            metrics['facts']=expected.world.current()==after.world.current()
    return dict(i=index,source=row['source'],session=row['session'],turn=row['turn'],text=row['text'],
                program=predicted.raw or single(predicted.calls),reply=predicted.response,error=predicted.error,
                target=row['calls'],proposed_tools=ops,metrics=metrics)

def totals(rows):
    counts=defaultdict(list)
    for row in rows:
        for k,v in row['metrics'].items():
            counts[k].append(v)
    return {k:[sum(vs),len(vs)] for k,vs in counts.items()}

def run(m,split,batch,timing=None,*,paired_groups=None):
    loaded=time.monotonic()
    groups=list(episodes((split,))) if paired_groups is None else paired_groups
    state=[initial_state(group[0]) for group in groups]
    gold=state.copy()
    # A rejected program rolls back the VM index. Match the actual user turn, not the count of commits.
    origins=[{} for _ in groups]
    success=[True]*len(groups)
    result=[]
    start=time.monotonic()
    prediction_seconds=0.
    batches=0
    for n in range(max(map(len,groups))):
        indices=[i for i,g in enumerate(groups) if len(g)>n]
        indices.sort(key=lambda i:len(groups[i][n]['syntax'])+len(scene_text(state[i])))
        for j in range(0,len(indices),batch):
            ids=indices[j:j+batch]
            xs=[Request(state[i],groups[i][n]['text'],groups[i][n]['syntax']) for i in ids]
            t=time.monotonic()
            outputs=m.run(xs)
            prediction_seconds+=time.monotonic()-t
            batches+=1
            for i,y in zip(ids,outputs,strict=True):
                row=groups[i][n]
                expected,row=live_step(gold[i],row)
                if DIALOGUE and y.session.index!=state[i].index:
                    origins[i][state[i].index]=gold[i].index
                rec=record(i,state[i],gold[i],expected,y,row,origins[i])
                success[i]&=rec['metrics']['success']
                if n+1==len(groups[i]):
                    rec['metrics']['complete']=success[i]
                    if n:
                        rec['metrics']['longer']=success[i]
                result.append(rec)
                gold[i]=expected
                state[i]=y.session
            if j%(batch*20)==0:
                print(len(result),'turns',round(time.monotonic()-start,1),'s',flush=True)
    result.sort(key=lambda r:(r['i'],int(r['turn'])))
    assert len(result)==(specification()['counts'][split+'.turns'] if paired_groups is None else sum(map(len,groups)))
    elapsed=time.monotonic()-start
    if timing is not None:
        timing.update(data_and_initial_boards=start-loaded,batch_limit=batch,batches=batches,
                      model_and_execution=prediction_seconds,reference_and_other=elapsed-prediction_seconds,
                      test_loop=elapsed)
    return result,elapsed

def panel(m,batch):
    import wording_test,course
    readings=json.loads((Path(os.environ['NX'])/'inputs.json').read_text())
    tasks=wording_test.test()
    states=[Session.start(Canvas.initial(t.nodes)) for t in tasks]
    rows=[dict(i=i,style=t.style,log=[],metrics={'all_steps':True}) for i,t in enumerate(tasks)]
    def ask(user):
        ids=list(user)
        for k in range(0,len(ids),batch):
            group=ids[k:k+batch]
            xs=[Request(states[i],user[i],readings[user[i]]) for i in group]
            for i,y in zip(group,m.run(xs),strict=True):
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
            if s.pending and visible(s)==visible(before[i]) and not rows[i]['log'][-1]['error']:
                field,anchor,options=s.pending
                if step['question']=='which' and STATE:
                    # The generic clarification now also records which endpoint was missing.
                    a,b=step['change'][1:3]
                    if anchor and field in ('from','to') and len(options)>1:
                        expected,missing=(a,b) if field=='to' else (b,a)
                        valid=s.scene.get(anchor).label==expected and any(s.scene.get(k).label==missing for k in options)
                elif field==step['question']:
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

def evaluate(mode,m,split,batch,timing=None):
    data,seconds=run(m,split,batch,timing)
    file=mode+'-'+split
    (WORK/(file+'.json')).write_text(json.dumps(data,ensure_ascii=False))
    report=dict(model=mode,partition=split,manifest=fingerprint(),seconds=seconds,counts=totals(data))
    print(report,flush=True)
    if split=='test':
        t=time.monotonic()
        records=panel(m,batch)
        if timing is not None:
            timing.update(dialogue_panel=time.monotonic()-t,panel_requests=sum(len(r['log']) for r in records))
        (WORK/(file+'-wording.json')).write_text(json.dumps(records,ensure_ascii=False))
        report['wording']=totals(records)
        print(report['wording'])
    if timing is not None:
        report['timing']=timing
    (WORK/(file+'-report.json')).write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    mode,split=sys.argv[1:3]
    loading=time.monotonic()
    m=Gemma() if mode=='toolLLM' else Wires(mode,sys.argv[3] if len(sys.argv)>3 else 'cpu')
    evaluate(mode,m,split,64 if mode=='toolLLM' else 96,dict(model_setup=time.monotonic()-loading))
