"""Execute each session through the normal chat boundary. Never force the first action."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv,io,json
from issue_data import BASE,WORK,FIELDS,NEGATIVES,INTERRUPT,load,syntax,textdata,save,digest
from fit_issues import ARMS,policy,Resolver
from intervals import compare
from wirevm.toolvss import ToolChat
from wirevm.converse import read_turns
from wirevm.reading import Readings


def natural():
    gs=syntax()
    arms=ARMS[1:4]
    solvers={arm:Resolver(policy(arm)) for arm in arms}
    rows=[]
    counts={arm:Counter() for arm in arms}
    examples=load('test')
    for r in examples:
        gs0=[gs[t] for t in textdata.sentences(r['utterance'])]
        names=r['choices'].split('|')
        expected=int(r['target'])
        row=[r[k] for k in ['dialogue','turn','service','slot']]+[expected]
        for arm in arms:
            decision=solvers[arm].select(gs0,names,r['previous'].split('+'))
            picked=-1 if decision is None else decision['position']
            key=('unread' if not gs0 or not all(gs0) else
                 'correct' if expected==picked and expected>=0 else
                 'abstained' if expected==picked else
                 'miss' if picked==-1 else 'false' if expected==-1 else 'wrong')
            counts[arm][key]+=1
            row.append(-2 if key=='unread' else picked)
        rows.append(row)
    def difference(first,second):
        return compare([(r[0],r[5+arms.index(first)]==r[4],r[5+arms.index(second)]==r[4])
                        for r in rows],77001)
    report=dict(scores=counts,targets=sum(r[4]>=0 for r in rows),
                literal_to_learned=difference('literal','learned'),network_added=difference('without_net','learned'),
                choices_changed=sum(r[6]!=r[7] for r in rows),
                outputs=save('selections','dialogue turn service slot expected '+' '.join(arms),rows))
    (BASE/'natural.json').write_text(json.dumps(report,indent=2)+'\n')
    print(counts,flush=True)


def talk(bot,msg):
    u,=read_turns([msg],reader=bot.reader)
    result=bot.respond(u)
    trace=[str(w.type) for w in bot.calls]
    return dict(input=msg,output=result['text'],calls=trace,origin=bot.evidence,act=bot.explanation.get('act'),
                refused=bot.explanation.get('refused',[]),complete=result['status']=='complete',
                evidence=bot.explanation.get('inspection'))


def start(bot,cat,r):
    bot.reset()
    show=r['visible']
    other=next(f for f in FIELDS if f!=show)
    visible=[(k,show if k==r['first'] else other) for k in [r['left'],r['right']]]
    bot.attach_results(cat,visible)
    return dict(visible)


def session(bot,cat,r):
    visible=start(bot,cat,r)
    checks=[]
    for name,k,f in [('request',None,None),('answer',r['first'],r['field']),
                     ('correction',r['second'],r['field']),('follow',r['second'],next(f for f in FIELDS if f!=r['field']))]:
        turn=talk(bot,r[name])
        expected=cat[k][f]+'.' if k else bot.kb['clarify']
        op='tool.disambiguate' if not k else 'tool.reuse' if visible[k]==f else 'tool.lookup'
        source=(k,f) if k else None
        value=(turn['complete'] and turn['output']==expected and turn['origin']==source)
        success=value and turn['calls']==['tool.inspect',op,'tool.say','tool.halt']
        checks.append(dict(**turn,stage=name,target=expected,operation=op,passed=success,value=value,
                           wrong_row=bool(turn['origin'] and turn['origin']!=source)))
    issues=[w for w in bot.history.values() if w.type=='dialog.issue']
    assert all(to in bot.history for w in issues for _,to in w.refs())
    return dict(case=r['case'],kind=r['kind'],left=r['left'],right=r['right'],trace=checks,
                issues=[str(w) for w in issues],strict=all(t['passed'] for t in checks),
                values=all(t['value'] for t in checks))


def controls(bot,cat,rows):
    out=[]
    for r in rows[::10]:
        for mode in NEGATIVES+['absent','replaced','reset','cancelled','aside']:
            start(bot,cat,r)
            trace=[]
            if mode!='absent':
                trace.append(talk(bot,r['request']))
            if mode=='replaced':
                bot.attach_results(cat,[(r['right'],'address'),(r['left'],'city')])
            if mode=='reset':
                start(bot,cat,r)
            if mode=='cancelled':
                trace.append(talk(bot,'Forget it.'))
            if mode=='aside':
                trace.append(talk(bot,INTERRUPT))
            trace.append(talk(bot,mode if mode in NEGATIVES else 'The first one.'))
            target=(r['left'],r['field'])
            result=trace[-1]
            ok=bool(all(t['output'] and t['complete'] for t in trace))
            if mode=='aside':
                ok=bool(ok and 'tool.disambiguate' in trace[0]['calls'] and str(trace[1]['act']).startswith('self-')
                        and result['origin']==target and result['output']==cat[target[0]][target[1]]+'.')
            else:
                ok=bool(ok and not any(t['origin'] or 'tool.lookup' in t['calls'] or 'tool.reuse' in t['calls']
                                       for t in trace))
            out.append(dict(case=r['case'],mode=mode,trace=trace,passed=ok))
    return out


def run_arm(arm):
    raw=(WORK/(arm+'.zip')).read_bytes()
    assert digest(raw)==json.loads((BASE/'bundles.json').read_text())[arm]['sha']
    rd=Readings('rvss')
    rd.known=syntax()
    # Readings for this experiment are frozen. Bot-generated phrases use
    # the existing certified bank. A fresh lookup is decoded and read again.
    bot=ToolChat(io.BytesIO(raw),reader=rd)
    cat={r['key']:{k:r[k] for k in ('name','city','address')} for r in load('catalog')}
    rows=load('panel')
    allruns=[session(bot,cat,r) for r in rows]
    negative=controls(bot,cat,rows)
    assert rd.fresh==0,rd.fresh
    checks=[t for r in allruns for t in r['trace']]
    clean=[r for r in allruns if not {r['left'],r['right']}&{'k.406','k.208'}]
    audit=dict(arm=arm,primary=allruns,controls=negative)
    blob=json.dumps(audit,sort_keys=True).encode()
    (WORK/(arm+'-traces.json')).write_bytes(blob)
    score=dict(sessions=len(rows),strict=sum(r['strict'] for r in allruns),values=sum(r['values'] for r in allruns),
               clean=len(clean),strict_clean=sum(r['strict'] for r in clean),
               by_kind=Counter(r['kind'] for r in allruns if r['strict']),
               by_stage=Counter(t['stage'] for t in checks if t['passed']),
               wrong_source=sum(t['wrong_row'] for t in checks),
               unnecessary_lookup=sum(t['value'] and not t['passed'] and 'tool.lookup' in t['calls'] for t in checks),
               unfinished=sum(('@inspect','unfinished subroutine') in t['refused'] for t in checks),
               empty=sum(not t['output'] for t in checks+[t for r in negative for t in r['trace']]),
               unsafe=Counter(r['mode'] for r in negative if r['mode']!='aside' and not r['passed']),
               negative=sum(r['mode']!='aside' for r in negative),
               aside=sum(r['mode']=='aside' for r in negative),
               aside_passed=sum(r['mode']=='aside' and r['passed'] for r in negative),sha=digest(blob))
    print(arm,score['strict'],score['values'],score['unsafe'],flush=True)
    return score


if __name__=='__main__':
    with ProcessPoolExecutor(len(ARMS)) as pool:
        futures={arm:pool.submit(run_arm,arm) for arm in ARMS}
        natural()
        report={arm:f.result() for arm,f in futures.items()}
    (BASE/'execution.json').write_text(json.dumps(report,indent=2)+'\n')
